"""The Main Snapchat Downloader Class."""

import concurrent.futures
import json
import os
import re

import requests
from loguru import logger

from snapchat_dl.downloader import download_url
from snapchat_dl.utils import APIResponseError
from snapchat_dl.utils import dump_response
from snapchat_dl.utils import MEDIA_TYPE
from snapchat_dl.utils import NoStoriesFound
from snapchat_dl.utils import strf_time
from snapchat_dl.utils import UserNotFoundError

VIDEO_EXTENSIONS = {"mp4", "mov", "mkv", "webm"}


class SnapchatDL:
    """Interact with Snapchat API to download story."""

    def __init__(
        self,
        directory_prefix=".",
        max_workers=2,
        limit_story=-1,
        sleep_interval=1,
        quiet=False,
        dump_json=False,
        filename_template="{date}_{snap_id}.{ext}",
    ):
        self.directory_prefix = os.path.abspath(os.path.normpath(directory_prefix))
        self.max_workers = max_workers
        self.limit_story = limit_story
        self.sleep_interval = sleep_interval
        self.quiet = quiet
        self.dump_json = dump_json
        self.filename_template = filename_template
        self.endpoint_web = "https://www.snapchat.com/add/{}/"
        self.regexp_web_json = (
            r'<script\s*id="__NEXT_DATA__"\s*type="application\/json">([^<]+)<\/script>'
        )
        self.response_ok = requests.codes.ok

    def _api_response(self, username):
        web_url = self.endpoint_web.format(username)
        response = requests.get(
            web_url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                ),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
                # Snapchat's edge returns 403 Forbidden unless Brotli is advertised.
                "Accept-Encoding": "gzip, deflate, br",
            },
            timeout=30,
        )
        if response.status_code == requests.codes.not_found:
            raise UserNotFoundError
        if response.status_code != self.response_ok:
            raise APIResponseError(f"HTTP {response.status_code} for {web_url}")
        return response.text

    @staticmethod
    def _rsc_entries(flight_data):
        """Yield entry objects from decoded RSC flight data."""
        decoder = json.JSONDecoder()
        for match in re.finditer(r'"entry":\{', flight_data):
            try:
                entry, _ = decoder.raw_decode(flight_data, match.end() - 1)
            except ValueError:
                continue
            if isinstance(entry, dict):
                yield entry

    def _web_fetch_story_from_rsc(self, chunks, username):
        """Extract active story from Next.js App Router RSC flight chunks."""
        try:
            flight_data = json.loads('"' + "".join(chunks) + '"')
        except ValueError as exc:
            raise APIResponseError from exc

        active_story = None
        story_href = re.compile(rf"^/@{re.escape(username)}/[^/]+$", re.IGNORECASE)
        for entry in self._rsc_entries(flight_data):
            href = entry.get("href", "")
            playback = entry.get("playback") or {}

            if playback.get("kind") != "story":
                continue
            if story_href.match(href):
                active_story = playback
                break

        if active_story is None:
            return [], {"username": username}, [], []

        timestamp = int((active_story.get("dateMs") or 0) / 1000)
        items = (active_story.get("sequence") or {}).get("items") or []
        stories = [
            {
                "snapId": {"value": item["id"]},
                "snapUrls": {"mediaUrl": item["src"]},
                "snapMediaType": 1 if item.get("kind") == "video" else 0,
                "timestampInSec": {"value": timestamp},
            }
            for item in items
        ]

        return stories, {"username": username}, [], []

    def _web_fetch_story(self, username):
        """Download user stories from Web."""
        response = self._api_response(username)

        # Current profile pages use the Next.js App Router and stream their
        # data as React Server Component rows via self.__next_f.push().
        chunks = re.findall(
            r'self\.__next_f\.push\(\[1,\s*"((?:[^"\\]|\\.)*)"\]\)', response
        )
        if chunks:
            return self._web_fetch_story_from_rsc(chunks, username)

        # Fallback for the legacy __NEXT_DATA__ page format.
        response_json_raw = re.findall(self.regexp_web_json, response)
        if not response_json_raw:
            raise APIResponseError

        try:
            response_json = json.loads(response_json_raw[0])
            page_props = response_json["props"]["pageProps"]
        except (IndexError, KeyError, ValueError) as exc:
            raise APIResponseError from exc

        if "userProfile" not in page_props:
            raise UserNotFoundError

        user_profile = page_props["userProfile"]
        field_id = user_profile["$case"]
        user_info = user_profile[field_id]

        story_data = page_props.get("story")
        stories = (
            story_data.get("snapList", [])
            if isinstance(story_data, dict)
            else []
        )
        curated_highlights = page_props.get("curatedHighlights", [])
        spot_highlights = page_props.get("spotHighlights", [])

        return stories, user_info, curated_highlights, spot_highlights

    @staticmethod
    def _resolve_extension(media_type):
        try:
            ext = str(MEDIA_TYPE[media_type]).lstrip(".").lower()
            return ext or "bin"
        except (IndexError, KeyError, TypeError):
            return "bin"

    def _build_output_path(self, username, snap_id, timestamp, ext):
        type_folder = "Videos" if ext in VIDEO_EXTENSIONS else "Images"
        dir_name = os.path.join(self.directory_prefix, username, type_folder)
        os.makedirs(dir_name, exist_ok=True)

        date_stamp = strf_time(timestamp, "%Y-%m-%d_%H-%M-%S")
        safe_snap_id = re.sub(r"[^A-Za-z0-9_-]", "_", str(snap_id))
        filename = self.filename_template.format(
            username=username,
            snap_id=safe_snap_id,
            date=date_stamp,
            ext=ext,
        )
        return dir_name, os.path.join(dir_name, filename)

    def download(self, username):
        """Download Snapchat Story for `username`."""
        stories, snap_user, *_ = self._web_fetch_story(username)

        if not stories:
            if not self.quiet:
                logger.info(f"\033[91m{username}\033[0m has no stories")
            raise NoStoriesFound

        if self.limit_story > -1:
            stories = stories[: self.limit_story]

        logger.info(f"[+] {username} has {len(stories)} stories")

        executor = concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers)
        try:
            for media in stories:
                snap_id = media["snapId"]["value"]
                media_url = media["snapUrls"]["mediaUrl"]
                media_type = media["snapMediaType"]
                timestamp = int(media["timestampInSec"]["value"])

                ext = self._resolve_extension(media_type)
                dir_name, media_output = self._build_output_path(
                    username, snap_id, timestamp, ext
                )

                if self.dump_json:
                    media_json = dict(media)
                    media_json["snapUser"] = snap_user
                    dump_response(media_json, media_output + ".json")

                executor.submit(
                    download_url, media_url, media_output, self.sleep_interval
                )
            executor.shutdown(wait=True)
        except KeyboardInterrupt:
            executor.shutdown(wait=False, cancel_futures=True)
            raise

        logger.info(f"[✔] {username} stories downloaded")

import ddgs
from yt_dlp import YoutubeDL

Real = ddgs.DDGS


class Search:
    def videos(self, words, max_results=8):
        try:
            results = Real().videos(words, safesearch="on", max_results=max_results)
            if results:
                return results
        except Exception as error:
            print(error)

        with YoutubeDL({"extract_flat": True, "quiet": True}) as ydl:
            found = ydl.extract_info(f"ytsearch{max_results}:{words}", download=False)
        return [{"title": v["title"],
                 "content": f"https://www.youtube.com/watch?v={v['id']}"}
                for v in found["entries"]]


ddgs.DDGS = Search

import bot5

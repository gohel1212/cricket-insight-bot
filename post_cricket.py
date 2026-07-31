import os
import json
import random
import urllib.parse
import requests

RAPIDAPI_KEY = os.environ["RAPIDAPI_KEY"]
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
BUFFER_ACCESS_TOKEN = os.environ["BUFFER_ACCESS_TOKEN"]
BUFFER_PROFILE_ID = os.environ["BUFFER_PROFILE_ID"]

FALLBACKS = [
    "Share an interesting fact about a cricket World Cup moment.",
    "Share a fun stat comparing two legendary batsmen.",
    "Share a fact about the fastest century in cricket history.",
    "Share a fact about a famous cricket comeback story.",
    "Share a lesser-known record from cricket history.",
]


def get_cricket_seed():
    try:
        url = "https://cricbuzz-cricket.p.rapidapi.com/matches/v1/recent"
        headers = {
            "X-RapidAPI-Key": RAPIDAPI_KEY,
            "X-RapidAPI-Host": "cricbuzz-cricket.p.rapidapi.com",
        }
        resp = requests.get(url, headers=headers, timeout=20)
        data = resp.json()
        for tm in data.get("typeMatches", []):
            for sm in tm.get("seriesMatches", []):
                wrapper = sm.get("seriesAdWrapper")
                if not wrapper:
                    continue
                for m in wrapper.get("matches", []):
                    info = m.get("matchInfo", {})
                    status = info.get("status", "")
                    if len(status) > 5:
                        t1 = info.get("team1", {}).get("teamName", "Team A")
                        t2 = info.get("team2", {}).get("teamName", "Team B")
                        return f"{t1} vs {t2}: {status}"
    except Exception:
        pass
    return random.choice(FALLBACKS)


def generate_post(seed):
    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": ANTHROPIC_API_KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    prompt = (
        f'You write short, punchy LinkedIn posts for a cricket page called "Cricket Insight". '
        f'Based on this seed: "{seed}", write:\n'
        "1. A LinkedIn caption (max 80 words, engaging, 1-2 emojis max)\n"
        "2. 5 relevant hashtags\n"
        "3. A short visual description (max 15 words) for an illustration to accompany the post "
        '(no real player names or logos, just a generic cricket scene/mood)\n\n'
        "Respond ONLY in this exact JSON format, nothing else, no markdown fences:\n"
        '{"caption": "...", "hashtags": "...", "image_prompt": "..."}'
    )
    body = {
        "model": "claude-haiku-4-5-20251001",
        "max_tokens": 500,
        "messages": [{"role": "user", "content": prompt}],
    }
    resp = requests.post(url, headers=headers, json=body, timeout=30)
    resp.raise_for_status()
    text = resp.json()["content"][0]["text"]
    try:
        return json.loads(text)
    except Exception:
        return {
            "caption": "Cricket never fails to surprise us.",
            "hashtags": "#Cricket #CricketInsight #CricketFans #CricketWorld #SportsUpdate",
            "image_prompt": "dramatic cricket stadium at sunset, cinematic lighting",
        }


def post_to_buffer(final_text, image_url):
    url = "https://api.bufferapp.com/1/updates/create.json"
    data = {
        "access_token": BUFFER_ACCESS_TOKEN,
        "profile_ids[]": BUFFER_PROFILE_ID,
        "text": final_text,
        "media[photo]": image_url,
    }
    resp = requests.post(url, data=data, timeout=30)
    print("Buffer response:", resp.status_code, resp.text)
    resp.raise_for_status()


def main():
    seed = get_cricket_seed()
    print("Seed used:", seed)

    post = generate_post(seed)
    final_text = f"{post['caption']}\n\n{post['hashtags']}"
    image_url = (
        "https://image.pollinations.ai/prompt/"
        + urllib.parse.quote(post["image_prompt"])
        + "?width=1080&height=1080&nologo=true"
    )

    print("Final text:\n", final_text)
    print("Image URL:", image_url)

    post_to_buffer(final_text, image_url)
    print("Posted successfully.")


if __name__ == "__main__":
    main()

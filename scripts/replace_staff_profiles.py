"""Replace staff test accounts 3–22. Does not touch ids 1, 2, or 23+.

Run on the server from the backend directory. Host Python has no packages;
the image does. The new file is not inside the image until the next build:

    docker compose cp scripts/replace_staff_profiles.py backend:/app/scripts/replace_staff_profiles.py
    docker compose exec backend python scripts/replace_staff_profiles.py

Password for every replaced account is 10203040. Emails are
tester3@mobauniverse.com … tester22@mobauniverse.com. Mail is already confirmed.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.database import SessionLocal
from app.models import User, UserGameRank, UserProfile
from app.security import hash_password

FIRST_ID = 3
LAST_ID = 22
PASSWORD = "10203040"

# game, rank, role slugs. Ranks are the exact strings the site accepts.
PROFILES: dict[int, dict] = {
    3: {
        "nickname": "NorthRoam",
        "bio": "I roam the lane that is about to lose a turret. Vision goes down before I walk in, and I leave the last hits where they are.",
        "games": [("mlbb", "Legend", ["5"])],
    },
    4: {
        "nickname": "WaveMid",
        "bio": "Mid lane, one wave at a time. I shove, look at the gold lane, and come back for my own cannon.",
        "games": [("mlbb", "Mythical Honor", ["3"])],
    },
    5: {
        "nickname": "CampPath",
        "bio": "Jungle is the job. I start on the side I can gank, take the kill, and go back to the camp I left.",
        "games": [("mlbb", "Mythical Immortal", ["2"])],
    },
    6: {
        "nickname": "QuietGold",
        "bio": "Gold lane. I would rather finish the item than start a fight in the river. The tower is where the wave gets last-hit when the bush is dark.",
        "games": [("mlbb", "Mythic", ["4"])],
    },
    7: {
        "nickname": "SideRoam",
        "bio": "I start on the exp side and cross to the marksman before turtle. Assists build the set, not the minion gold.",
        "games": [("mlbb", "Grandmaster", ["5"])],
    },
    8: {
        "nickname": "RiverMid",
        "bio": "The river is a second lane, but only after the wave is clear. I rotate for the marksman when my cannon is already pushed.",
        "games": [("mlbb", "Mythical Glory", ["3"])],
    },
    9: {
        "nickname": "FirstCamp",
        "bio": "First gank goes to the lane that shoved, not to the one that typed first. The second camp is still waiting when I get back.",
        "games": [("mlbb", "Mythical Honor", ["2"])],
    },
    10: {
        "nickname": "LateGold",
        "bio": "I play for the late fight. A plate is fine to give up if the river is theirs. Lord is where the finished item shows up.",
        "games": [("mlbb", "Mythic 1-24 stars", ["4"])],
    },
    11: {
        "nickname": "ExpHold",
        "bio": "Exp is a duel until turtle, then it is a walk to the pit. I do not cross the map for a fight the wave will lose first.",
        "games": [("mlbb", "Epic", ["1"])],
    },
    12: {
        "nickname": "LaneWatch",
        "bio": "Roam with a habit of standing where the gank is shorter than the exit. I check the bush, then I leave the farm alone.",
        "games": [("mlbb", "Legend", ["5"]), ("wildrift", "Emerald", ["5"])],
    },
    13: {
        "nickname": "MidCannon",
        "bio": "Center wave first. A missing mid call is only honest after the cannon is shoved, not instead of it.",
        "games": [("mlbb", "Mythic", ["3"])],
    },
    14: {
        "nickname": "JungleSide",
        "bio": "I clear the side next to the lane that can be ganked. After the kill I am back in the camp, not on the marksman's wave.",
        "games": [("mlbb", "Mythical Glory", ["2"])],
    },
    15: {
        "nickname": "ExpTower",
        "bio": "The turret is the point of the exp lane. A kill that gives away the wave is a loss. I recall on a shove and come back before theirs does.",
        "games": [("mlbb", "Grandmaster", ["1"]), ("lol", "Platinum", ["1"])],
    },
    16: {
        "nickname": "GoldPlate",
        "bio": "Marksman still learning to ignore one plate when the river has no vision. The item comes from minions, not from a walk into their bush.",
        "games": [("mlbb", "Master", ["4"])],
    },
    17: {
        "nickname": "RoamPit",
        "bio": "I play the setup for turtle, not the farm beside it. If the pit is on the other half and the wave is crashing, I stay.",
        "games": [("mlbb", "Mythical Honor", ["5"])],
    },
    18: {
        "nickname": "MidMap",
        "bio": "Mid is a map role. I look at who is missing before I step into the river, and I do not take the gold wave on the way.",
        "games": [("mlbb", "Mythical Glory", ["3"])],
    },
    19: {
        "nickname": "CampFirst",
        "bio": "Jungle path over a random walk. The near turtle is the objective. A full clear on the wrong side is how the marksman lane gets lost.",
        "games": [("mlbb", "Mythic 1-24 stars", ["2"])],
    },
    20: {
        "nickname": "ExpTrade",
        "bio": "Short trade, shove, leave. Exp is not a second gold lane, and I do not stay for a fight that already started without me.",
        "games": [("mlbb", "Legend", ["1"])],
    },
    21: {
        "nickname": "GloryMix",
        "bio": "Jungle or mid, whichever side of the queue is open. The camp next to the losing lane is the one I clear first.",
        "games": [("mlbb", "Mythical Glory", ["2", "3"]), ("wildrift", "Diamond", ["2"])],
    },
    22: {
        "nickname": "MapExp",
        "bio": "Exp in Mobile Legends, top when the party opens League. I take the short trade and walk to the objective on my half of the map.",
        "games": [("mlbb", "Mythical Immortal", ["1"]), ("lol", "Emerald", ["1"])],
    },
}


def main() -> None:
    if set(PROFILES) != set(range(FIRST_ID, LAST_ID + 1)):
        raise SystemExit("Profile table must be exactly ids 3 through 22.")

    db = SessionLocal()
    try:
        password_hash = hash_password(PASSWORD)
        for user_id, spec in PROFILES.items():
            if user_id < FIRST_ID or user_id > LAST_ID:
                raise SystemExit(f"Refusing to touch id {user_id}.")
            user = db.get(User, user_id)
            if user is None:
                raise SystemExit(f"No user with id {user_id}. Nothing was saved.")
            if user.role != "user":
                raise SystemExit(f"Id {user_id} has role {user.role}. Nothing was saved.")

            email = f"tester{user_id}@mobauniverse.com"
            username = f"tester{user_id}"
            clash = db.scalar(
                select(User.id).where(
                    User.id != user_id,
                    (User.email == email) | (User.username == username),
                )
            )
            if clash is not None:
                raise SystemExit(
                    f"Email or username for id {user_id} is already used by id {clash}. Nothing was saved."
                )

            user.email = email
            user.username = username
            user.password_hash = password_hash
            user.email_verified = True
            user.token_version = (user.token_version or 0) + 1
            user.profile_edit_unlocked = True

            profile = user.profile
            if profile is None:
                profile = UserProfile(
                    user_id=user.id,
                    nickname=spec["nickname"],
                    bio=spec["bio"],
                    social_links={},
                    moderation_status="approved",
                    moderation_note="",
                    is_public=True,
                )
                db.add(profile)
                db.flush()
            else:
                for old in list(profile.game_ranks):
                    db.delete(old)
                db.flush()

            profile.nickname = spec["nickname"]
            profile.bio = spec["bio"]
            profile.telegram_url = None
            profile.social_links = {}
            profile.moderation_status = "approved"
            profile.moderation_note = ""
            profile.is_public = True

            for order, (game, rank, roles) in enumerate(spec["games"]):
                db.add(
                    UserGameRank(
                        profile_id=profile.id,
                        game=game,
                        rank=rank,
                        roles=roles,
                        sort_order=order,
                    )
                )
            print(f"{user_id}  {email}  {username}  {spec['nickname']}")

        db.commit()
        print("Saved ids 3–22. Ids 1, 2, and 23+ were not changed.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()

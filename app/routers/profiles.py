from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.orm import Session, load_only, selectinload

from app.database import get_db
from app.deps import get_current_user, get_optional_user
from app.game_options import GAMES, RANKS, ROLES
from app.server_regions import SERVER_REGIONS
from app.models import (
    ContactRequest,
    ContactRequestStatus,
    ModerationStatus,
    Quiz,
    QuizTranslation,
    User,
    UserGameRank,
    UserProfile,
    UserQuizResult,
    UserRole,
)
from app.schemas import (
    ContactPageOut,
    ContactUserOut,
    GameOptionsOut,
    GameRankOut,
    OwnProfileOut,
    ProfileContactsUpdateIn,
    ProfileGamesUpdateIn,
    ProfilePartyIn,
    ProfileTestsIn,
    ProfileUpdateIn,
    QuizResultPublicOut,
    PublicProfileCardOut,
    PublicProfileOut,
    PublicProfilePageOut,
    RoleOptionOut,
    SocialLinkOut,
    VisitIn,
    VisitOut,
)

router = APIRouter(prefix="/api", tags=["profiles"])

_TELEGRAM_LABELS = frozenset({"telegram", "tg"})
_VIP_CLICKS = 10
_VIP_WINDOW = timedelta(hours=24)


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def profile_is_vip(profile: UserProfile, now: datetime | None = None) -> bool:
    until = _aware(profile.vip_until)
    if until is None:
        return False
    return until > (now or datetime.now(timezone.utc))


def _countable_path(path: str) -> str | None:
    value = path.strip()
    if not value.startswith("/") or len(value) > 255 or "\\" in value:
        return None
    if value.startswith("/admin"):
        return None
    if value in ("/ru", "/en") or value.startswith("/ru/") or value.startswith("/en/"):
        return value
    return None


def _parse_contacts(profile: UserProfile) -> list[SocialLinkOut]:
    raw = profile.social_links or {}
    out: list[SocialLinkOut] = []
    if isinstance(raw, list):
        for item in raw:
            if not isinstance(item, dict):
                continue
            label = str(item.get("label") or "").strip()
            url = str(item.get("url") or "").strip()
            if not label or not url:
                continue
            out.append(SocialLinkOut(label=label, url=url, is_public=bool(item.get("is_public"))))
    elif isinstance(raw, dict):
        for key, value in raw.items():
            url = str(value or "").strip()
            if url:
                out.append(SocialLinkOut(label=str(key), url=url, is_public=True))
    has_tg = any(c.label.lower() in _TELEGRAM_LABELS for c in out)
    if profile.telegram_url and not has_tg:
        out.insert(0, SocialLinkOut(label="Telegram", url=profile.telegram_url, is_public=False))
    return out


def _game_outs(profile: UserProfile) -> list[GameRankOut]:
    return [
        GameRankOut(
            game=g.game,
            rank=g.rank,
            roles=[str(r) for r in (g.roles or [])],
            sort_order=g.sort_order,
        )
        for g in profile.game_ranks
    ]


def _to_card(profile: UserProfile) -> PublicProfileCardOut:
    return PublicProfileCardOut(
        user_id=profile.user_id,
        nickname=profile.nickname,
        games=_game_outs(profile),
        is_vip=profile_is_vip(profile),
        party_status=profile.party_status or "none",
        server_region=profile.server_region or "",
        voice_chat=profile.voice_chat or "",
    )


def _quiz_results(db: Session, user_id: int, lang: str) -> list[QuizResultPublicOut]:
    language = "en" if lang == "en" else "ru"
    rows = db.execute(
        select(UserQuizResult, QuizTranslation.title)
        .join(Quiz, Quiz.slug == UserQuizResult.quiz_slug)
        .outerjoin(
            QuizTranslation,
            and_(QuizTranslation.quiz_id == Quiz.id, QuizTranslation.lang == language),
        )
        .where(UserQuizResult.user_id == user_id)
        .order_by(UserQuizResult.updated_at.desc(), UserQuizResult.id.desc())
    ).all()
    return [
        QuizResultPublicOut(
            slug=result.quiz_slug,
            game=result.game or "mlbb",
            role=result.role or "",
            title=title or result.quiz_slug,
            score=result.score,
            total=result.total,
        )
        for result, title in rows
    ]


def _to_public(
    profile: UserProfile,
    *,
    include_private: bool = False,
    contact_status: str | None = None,
    quiz_results: list[QuizResultPublicOut] | None = None,
) -> PublicProfileOut:
    contacts = _parse_contacts(profile)
    visible = contacts if include_private else [c for c in contacts if c.is_public]
    telegram = next((c.url for c in visible if c.label.lower() in _TELEGRAM_LABELS), None)
    social_dict = {c.label: c.url for c in visible}
    return PublicProfileOut(
        id=profile.user_id,
        user_id=profile.user_id,
        nickname=profile.nickname,
        bio=profile.bio,
        telegram_url=telegram,
        social_links=social_dict,
        contacts=visible,
        games=_game_outs(profile),
        moderation_status=profile.moderation_status,
        is_public=profile.is_public,
        contact_status=contact_status,
        is_vip=profile_is_vip(profile),
        party_status=profile.party_status or "none",
        server_region=profile.server_region or "",
        voice_chat=profile.voice_chat or "",
        quiz_results=quiz_results or [],
    )


def _ensure_own_profile(db: Session, user: User) -> UserProfile:
    profile = _get_own_profile(db, user.id)
    if profile:
        return profile
    profile = UserProfile(
        user_id=user.id,
        nickname=user.username or user.email.split("@")[0],
        bio="",
        moderation_status=ModerationStatus.draft.value,
        moderation_note="",
        is_public=False,
    )
    db.add(profile)
    db.commit()
    ensured = _get_own_profile(db, user.id)
    if not ensured:
        raise HTTPException(status_code=500, detail="Failed to create profile")
    return ensured


def _can_edit(_user: User, profile: UserProfile) -> bool:
    """Editable until submitted; while pending, fields stay visible but locked."""
    return profile.moderation_status in (
        ModerationStatus.draft.value,
        ModerationStatus.rejected.value,
        ModerationStatus.approved.value,
    )


def _to_own(user: User, profile: UserProfile, db: Session, lang: str = "ru") -> OwnProfileOut:
    public = _to_public(
        profile,
        include_private=True,
        quiz_results=_quiz_results(db, user.id, lang),
    )
    data = public.model_dump()
    data.update(
        {
            "moderation_status": profile.moderation_status,
            "moderation_note": profile.moderation_note or "",
            "is_public": profile.is_public,
            "profile_edit_unlocked": user.profile_edit_unlocked,
            "can_edit": _can_edit(user, profile),
            "show_quiz_results": bool(profile.show_quiz_results),
        }
    )
    return OwnProfileOut(**data)


def _get_own_profile(db: Session, user_id: int) -> UserProfile | None:
    return db.scalar(
        select(UserProfile)
        .where(UserProfile.user_id == user_id)
        .options(selectinload(UserProfile.game_ranks))
    )


@router.get("/profile/options", response_model=GameOptionsOut)
def profile_options():
    roles = {
        game: [RoleOptionOut.model_validate(item) for item in items] for game, items in ROLES.items()
    }
    return GameOptionsOut(games=GAMES, ranks=RANKS, roles=roles)


@router.post("/me/visits", response_model=VisitOut)
def record_visit(
    body: VisitIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Count a page change for the signed-in user. Ten changes grant VIP for 24 hours."""
    now = datetime.now(timezone.utc)
    path = _countable_path(body.path)
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    if profile is not None and (path is None or path == profile.nav_last_path):
        return VisitOut(
            nav_count=int(profile.nav_count or 0),
            is_vip=profile_is_vip(profile, now),
            vip_until=_aware(profile.vip_until),
        )
    if profile is None:
        profile = _ensure_own_profile(db, user)
    profile = db.scalar(
        select(UserProfile).where(UserProfile.user_id == user.id).with_for_update()
    )
    if profile is None:
        raise HTTPException(status_code=500, detail="Failed to create profile")
    same_path = path is not None and path == profile.nav_last_path
    if path is not None and not same_path:
        profile.nav_count = int(profile.nav_count or 0) + 1
        profile.nav_last_path = path
        profile.nav_last_at = now
        if profile.nav_count >= _VIP_CLICKS:
            profile.nav_count = 0
            current_until = _aware(profile.vip_until)
            start = current_until if current_until and current_until > now else now
            profile.vip_until = start + _VIP_WINDOW
        db.commit()
        db.refresh(profile)

    return VisitOut(
        nav_count=int(profile.nav_count or 0),
        is_vip=profile_is_vip(profile, now),
        vip_until=_aware(profile.vip_until),
    )


@router.get("/me/profile", response_model=OwnProfileOut)
def get_my_profile(
    lang: str = Query("ru"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _ensure_own_profile(db, user)
    return _to_own(user, profile, db, lang)


@router.put("/me/profile", response_model=OwnProfileOut)
def update_my_profile(
    body: ProfileUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _ensure_own_profile(db, user)
    if not _can_edit(user, profile):
        raise HTTPException(
            status_code=403,
            detail="Profile is under review — cancel submission to edit again",
        )

    profile.nickname = body.nickname.strip()
    profile.bio = body.bio.strip()
    profile.telegram_url = (body.telegram_url or "").strip() or None
    if profile.moderation_status == ModerationStatus.approved.value:
        profile.moderation_status = ModerationStatus.pending.value
        profile.is_public = False
        profile.moderation_note = ""
    db.commit()
    profile = _get_own_profile(db, user.id)
    return _to_own(user, profile, db)  # type: ignore[arg-type]


@router.put("/me/profile/games", response_model=OwnProfileOut)
def update_my_games(
    body: ProfileGamesUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Games/ranks/roles from dropdowns — save anytime, no moderation."""
    profile = _ensure_own_profile(db, user)
    profile.game_ranks.clear()
    db.flush()
    for i, g in enumerate(body.games):
        profile.game_ranks.append(
            UserGameRank(
                game=g.game,
                rank=g.rank.strip(),
                roles=list(str(r) for r in g.roles),
                sort_order=g.sort_order or i,
            )
        )
    db.commit()
    profile = _get_own_profile(db, user.id)
    return _to_own(user, profile, db)  # type: ignore[arg-type]


@router.put("/me/profile/party", response_model=OwnProfileOut)
def update_my_party(
    body: ProfilePartyIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Looking-for-party status. Saved immediately, no moderation."""
    profile = _ensure_own_profile(db, user)
    profile.party_status = body.party_status
    profile.server_region = body.server_region
    profile.voice_chat = body.voice_chat
    db.commit()
    profile = _get_own_profile(db, user.id)
    return _to_own(user, profile, db)  # type: ignore[arg-type]


@router.put("/me/profile/contacts", response_model=OwnProfileOut)
def update_my_contacts(
    body: ProfileContactsUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _ensure_own_profile(db, user)
    dumped = [c.model_dump() for c in body.contacts]
    profile.social_links = dumped
    telegram = next((c for c in body.contacts if c.label.lower() in _TELEGRAM_LABELS), None)
    profile.telegram_url = telegram.url if telegram else None
    db.commit()
    profile = _get_own_profile(db, user.id)
    return _to_own(user, profile, db)  # type: ignore[arg-type]


@router.post("/me/profile/submit", response_model=OwnProfileOut)
def submit_my_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = _ensure_own_profile(db, user)
    if profile.moderation_status == ModerationStatus.pending.value:
        raise HTTPException(status_code=400, detail="Already submitted for review")
    if not profile.nickname.strip():
        raise HTTPException(status_code=400, detail="Nickname is required")

    profile.moderation_status = ModerationStatus.pending.value
    profile.moderation_note = ""
    profile.is_public = False
    db.commit()
    profile = _get_own_profile(db, user.id)
    return _to_own(user, profile, db)  # type: ignore[arg-type]


@router.post("/me/profile/cancel", response_model=OwnProfileOut)
def cancel_my_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = _get_own_profile(db, user.id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    if profile.moderation_status != ModerationStatus.pending.value:
        raise HTTPException(status_code=400, detail="Nothing to cancel")
    profile.moderation_status = ModerationStatus.draft.value
    profile.is_public = False
    db.commit()
    profile = _get_own_profile(db, user.id)
    return _to_own(user, profile, db)  # type: ignore[arg-type]


@router.put("/me/profile/tests", response_model=OwnProfileOut)
def update_my_tests(
    body: ProfileTestsIn,
    lang: str = Query("ru"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Show or hide saved test scores on the public profile. Answers stay private."""
    profile = _ensure_own_profile(db, user)
    profile.show_quiz_results = body.show_quiz_results
    db.commit()
    profile = _get_own_profile(db, user.id)
    return _to_own(user, profile, db, lang)  # type: ignore[arg-type]


def _nickname_like(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


@router.get("/users", response_model=PublicProfilePageOut)
def list_public_profiles(
    response: Response,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q: str | None = Query(None, max_length=80),
    game: str | None = Query(None, max_length=20),
    rank: str | None = Query(None, max_length=80),
    role: str | None = Query(None, max_length=8),
    party: str | None = Query(None, max_length=20),
    region: str | None = Query(None, max_length=20),
    voice: str | None = Query(None, max_length=20),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "public, max-age=30"
    filters = [
        UserProfile.moderation_status == ModerationStatus.approved.value,
        UserProfile.is_public.is_(True),
        User.role.not_in((UserRole.admin.value, UserRole.moderator.value)),
    ]
    search = (q or "").strip()
    if search:
        filters.append(UserProfile.nickname.ilike(_nickname_like(search), escape="\\"))
    game_slug = (game or "").strip().lower()
    rank_name = (rank or "").strip()
    role_slug = (role or "").strip()
    rank_match = []
    if game_slug:
        rank_match.append(UserGameRank.game == game_slug)
    if rank_name:
        rank_match.append(UserGameRank.rank == rank_name)
    if role_slug:
        rank_match.append(UserGameRank.roles.contains([role_slug]))
    if rank_match:
        filters.append(UserProfile.game_ranks.any(and_(*rank_match)))
    party_status = (party or "").strip().lower()
    if party_status in {"none", "party", "duo", "trio", "full"}:
        filters.append(UserProfile.party_status == party_status)
    server_region = (region or "").strip().lower()
    if server_region in SERVER_REGIONS:
        filters.append(UserProfile.server_region == server_region)
    voice_chat = (voice or "").strip().lower()
    if voice_chat in {"with", "without"}:
        filters.append(UserProfile.voice_chat == voice_chat)

    total = (
        db.scalar(
            select(func.count())
            .select_from(UserProfile)
            .join(User, UserProfile.user_id == User.id)
            .where(*filters)
        )
        or 0
    )
    rows = db.scalars(
        select(UserProfile)
        .join(User, UserProfile.user_id == User.id)
        .where(*filters)
        .options(
            load_only(
                UserProfile.id,
                UserProfile.user_id,
                UserProfile.nickname,
                UserProfile.vip_until,
                UserProfile.party_status,
                UserProfile.server_region,
                UserProfile.voice_chat,
            ),
            selectinload(UserProfile.game_ranks).load_only(
                UserGameRank.id,
                UserGameRank.profile_id,
                UserGameRank.game,
                UserGameRank.rank,
                UserGameRank.roles,
                UserGameRank.sort_order,
            ),
        )
        .order_by(UserProfile.user_id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return PublicProfilePageOut(
        items=[_to_card(p) for p in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/users/{user_id}", response_model=PublicProfileOut)
def get_public_profile(
    user_id: int,
    lang: str = Query("ru"),
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_optional_user),
):
    profile = db.scalar(
        select(UserProfile)
        .where(UserProfile.user_id == user_id)
        .options(selectinload(UserProfile.game_ranks))
    )
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    quiz_results = _quiz_results(db, user_id, lang) if profile.show_quiz_results else []

    if viewer is not None and (
        viewer.id == user_id or viewer.role in (UserRole.admin.value, UserRole.moderator.value)
    ):
        return _to_public(
            profile,
            include_private=True,
            quiz_results=quiz_results,
        )

    if not (
        profile.moderation_status == ModerationStatus.approved.value
        and profile.is_public
    ):
        raise HTTPException(status_code=404, detail="Profile not found")

    contact_status = None
    include_private = False
    if viewer is not None:
        row = db.scalar(
            select(ContactRequest).where(
                ContactRequest.requester_id == viewer.id,
                ContactRequest.target_id == user_id,
            )
        )
        if row is not None:
            contact_status = row.status
            include_private = row.status == ContactRequestStatus.accepted.value
    return _to_public(
        profile,
        include_private=include_private,
        contact_status=contact_status,
        quiz_results=quiz_results,
    )


def _nickname(db: Session, user_id: int) -> str:
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))
    if profile and profile.nickname:
        return profile.nickname
    user = db.get(User, user_id)
    return user.username if user else ""


def _contact_page(db: Session, rows: list[ContactRequest], viewer_id: int) -> list[ContactUserOut]:
    """Same cards as one-by-one lookup, without a query per row."""
    other_ids = {
        row.target_id if row.requester_id == viewer_id else row.requester_id
        for row in rows
    }
    profiles: dict[int, UserProfile] = {}
    if other_ids:
        profiles = {
            profile.user_id: profile
            for profile in db.scalars(select(UserProfile).where(UserProfile.user_id.in_(other_ids))).all()
        }
    missing = [user_id for user_id in other_ids if not (profiles.get(user_id) and profiles[user_id].nickname)]
    usernames: dict[int, str] = {}
    if missing:
        usernames = {
            account.id: account.username
            for account in db.scalars(select(User).where(User.id.in_(missing))).all()
        }
    items: list[ContactUserOut] = []
    for row in rows:
        outgoing = row.requester_id == viewer_id
        other_id = row.target_id if outgoing else row.requester_id
        profile = profiles.get(other_id)
        nickname = profile.nickname if profile and profile.nickname else usernames.get(other_id, "")
        contacts = None
        if outgoing and row.status == ContactRequestStatus.accepted.value:
            contacts = _parse_contacts(profile) if profile else []
        items.append(
            ContactUserOut(
                request_id=row.id,
                user_id=other_id,
                nickname=nickname,
                direction="outgoing" if outgoing else "incoming",
                status=row.status,
                contacts=contacts,
            )
        )
    return items


def _contact_out(db: Session, row: ContactRequest, viewer_id: int) -> ContactUserOut:
    outgoing = row.requester_id == viewer_id
    other_id = row.target_id if outgoing else row.requester_id
    contacts = None
    if outgoing and row.status == ContactRequestStatus.accepted.value:
        profile = db.scalar(select(UserProfile).where(UserProfile.user_id == row.target_id))
        contacts = _parse_contacts(profile) if profile else []
    return ContactUserOut(
        request_id=row.id,
        user_id=other_id,
        nickname=_nickname(db, other_id),
        direction="outgoing" if outgoing else "incoming",
        status=row.status,
        contacts=contacts,
    )


@router.post("/users/{user_id}/contact-request", response_model=ContactUserOut)
def request_contacts(
    user_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _purge_deleted_contacts(db)
    if user_id == user.id:
        raise HTTPException(status_code=400, detail="Cannot request your own contacts")
    if not db.get(User, user_id):
        raise HTTPException(status_code=404, detail="User not found")
    row = db.scalar(
        select(ContactRequest).where(
            ContactRequest.requester_id == user.id,
            ContactRequest.target_id == user_id,
        )
    )
    if row is None:
        row = ContactRequest(
            requester_id=user.id,
            target_id=user_id,
            status=ContactRequestStatus.pending.value,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
    elif row.status in (
        ContactRequestStatus.declined.value,
        ContactRequestStatus.deleted.value,
    ):
        row.status = ContactRequestStatus.pending.value
        row.deleted_at = None
        db.commit()
        db.refresh(row)
    return _contact_out(db, row, user.id)


_CONTACT_PAGE = 20
_DELETED_KEEP = timedelta(days=30)
_CONTACT_VIEWS = {"unapproved", "approved", "deleted", "sent"}


def _purge_deleted_contacts(db: Session) -> None:
    cutoff = datetime.now(timezone.utc) - _DELETED_KEEP
    db.execute(
        delete(ContactRequest).where(
            ContactRequest.status == ContactRequestStatus.deleted.value,
            ContactRequest.deleted_at.is_not(None),
            ContactRequest.deleted_at < cutoff,
        )
    )
    db.commit()


@router.get("/me/contacts", response_model=ContactPageOut)
def my_contacts(
    view: str = Query("unapproved"),
    page: int = Query(1, ge=1),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if view not in _CONTACT_VIEWS:
        raise HTTPException(status_code=400, detail="invalid contact view")
    _purge_deleted_contacts(db)
    stmt = select(ContactRequest)
    if view == "unapproved":
        stmt = stmt.where(
            ContactRequest.target_id == user.id,
            ContactRequest.status.in_(
                (ContactRequestStatus.pending.value, ContactRequestStatus.declined.value)
            ),
        )
    elif view == "approved":
        stmt = stmt.where(
            ContactRequest.target_id == user.id,
            ContactRequest.status == ContactRequestStatus.accepted.value,
        )
    elif view == "deleted":
        stmt = stmt.where(
            or_(ContactRequest.requester_id == user.id, ContactRequest.target_id == user.id),
            ContactRequest.status == ContactRequestStatus.deleted.value,
        )
    else:
        stmt = stmt.where(
            ContactRequest.requester_id == user.id,
            ContactRequest.status != ContactRequestStatus.deleted.value,
        )
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(ContactRequest.updated_at.desc(), ContactRequest.id.desc())
        .offset((page - 1) * _CONTACT_PAGE)
        .limit(_CONTACT_PAGE)
    ).all()
    return ContactPageOut(
        items=_contact_page(db, rows, user.id),
        total=int(total),
        page=page,
        page_size=_CONTACT_PAGE,
    )


@router.post("/me/contacts/{request_id}/accept", response_model=ContactUserOut)
def accept_contact_request(
    request_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.get(ContactRequest, request_id)
    if row is None or row.target_id != user.id:
        raise HTTPException(status_code=404, detail="Request not found")
    if row.status == ContactRequestStatus.deleted.value:
        raise HTTPException(status_code=400, detail="Request is deleted")
    row.status = ContactRequestStatus.accepted.value
    db.commit()
    db.refresh(row)
    return _contact_out(db, row, user.id)


@router.post("/me/contacts/{request_id}/decline", response_model=ContactUserOut)
def decline_contact_request(
    request_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.get(ContactRequest, request_id)
    if row is None or row.target_id != user.id:
        raise HTTPException(status_code=404, detail="Request not found")
    if row.status == ContactRequestStatus.deleted.value:
        raise HTTPException(status_code=400, detail="Request is deleted")
    row.status = ContactRequestStatus.declined.value
    db.commit()
    db.refresh(row)
    return _contact_out(db, row, user.id)


@router.delete("/me/contacts/{request_id}", response_model=ContactUserOut)
def delete_contact_request(
    request_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.get(ContactRequest, request_id)
    if row is None or user.id not in (row.requester_id, row.target_id):
        raise HTTPException(status_code=404, detail="Request not found")
    if row.status != ContactRequestStatus.deleted.value:
        row.status = ContactRequestStatus.deleted.value
        row.deleted_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(row)
    return _contact_out(db, row, user.id)

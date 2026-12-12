"""CRUD de usuarios, protegido para el rol `admin`."""

from fastapi import APIRouter, HTTPException, Query, Request, Response, status

from app.core.eventos import emitir
from app.modules.auth.deps import AdminUser, DbSession
from app.modules.auth.esquemas_usuario import AdminPasswordReset, UserCreate, UserOut, UserUpdate
from app.modules.auth.modelo import User
from app.modules.auth.security import hash_password
from app.schemas.pagination import Page

router = APIRouter(prefix="/users", tags=["users"])


def _get_user_or_404(db: DbSession, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")
    return user


@router.get("", response_model=Page[UserOut])
def list_users(
    db: DbSession,
    _admin: AdminUser,
    search: str | None = Query(default=None, max_length=255),
    role: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
) -> Page[UserOut]:
    """Lista usuarios con búsqueda, filtros y paginación."""
    query = db.query(User)
    if search:
        pattern = f"%{search.lower()}%"
        query = query.filter(
            User.email.ilike(pattern) | User.full_name.ilike(pattern)
        )
    if role:
        query = query.filter(User.role == role)
    if is_active is not None:
        query = query.filter(User.is_active.is_(is_active))

    total = query.count()
    users = (
        query.order_by(User.id).offset((page - 1) * page_size).limit(page_size).all()
    )
    pages = (total + page_size - 1) // page_size
    return Page[UserOut](
        items=[UserOut.model_validate(u) for u in users],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    request: Request, db: DbSession, payload: UserCreate, _admin: AdminUser
) -> UserOut:
    """Crea un usuario nuevo."""
    email = payload.email.lower()
    if db.query(User).filter(User.email == email).first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="El correo ya está registrado"
        )
    user = User(
        email=email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    emitir(
        "auditoria",
        db=db,
        user=_admin,
        action="create",
        entity="user",
        detail=email,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: int, db: DbSession, _admin: AdminUser) -> UserOut:
    """Devuelve un usuario por id."""
    return UserOut.model_validate(_get_user_or_404(db, user_id))


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    request: Request,
    db: DbSession,
    payload: UserUpdate,
    current_admin: AdminUser,
) -> UserOut:
    """Actualiza los campos modificables de un usuario."""
    user = _get_user_or_404(db, user_id)
    data = payload.model_dump(exclude_unset=True)

    if data.get("email"):
        new_email = data["email"].lower()
        if new_email != user.email and db.query(User).filter(User.email == new_email).first():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="El correo ya está registrado"
            )
        user.email = new_email
    if "full_name" in data:
        user.full_name = data["full_name"]
    if data.get("role"):
        if user.id == current_admin.id and data["role"] != "admin":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes quitarte a ti mismo el rol admin",
            )
        user.role = data["role"]
    if "is_active" in data and data["is_active"] is not None:
        if user.id == current_admin.id and not data["is_active"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes desactivar tu propia cuenta",
            )
        user.is_active = data["is_active"]
    if data.get("password"):
        user.hashed_password = hash_password(data["password"])
    if data.get("password") or ("is_active" in data and data["is_active"] is False):
        # Contraseña nueva o cuenta desactivada: revocar sesiones del usuario.
        user.token_version += 1

    emitir(
        "auditoria",
        db=db,
        user=current_admin,
        action="update",
        entity="user",
        detail=user.email,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int, request: Request, db: DbSession, current_admin: AdminUser
) -> Response:
    """Elimina un usuario. El propio admin no puede eliminarse."""
    if user_id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="No puedes eliminar tu propia cuenta"
        )
    user = _get_user_or_404(db, user_id)
    email = user.email
    db.delete(user)
    emitir(
        "auditoria",
        db=db,
        user=current_admin,
        action="delete",
        entity="user",
        detail=email,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{user_id}/reset-password", response_model=UserOut)
def admin_reset_password(
    user_id: int,
    request: Request,
    db: DbSession,
    payload: AdminPasswordReset,
    current_admin: AdminUser,
) -> UserOut:
    """Reseteo administrativo de contraseña (alternativa cuando SMTP está desactivado)."""
    user = _get_user_or_404(db, user_id)
    user.hashed_password = hash_password(payload.new_password)
    user.token_version += 1
    emitir(
        "auditoria",
        db=db,
        user=current_admin,
        action="admin_reset_password",
        entity="user",
        detail=user.email,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)

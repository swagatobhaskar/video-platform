from fastapi.routing import APIRouter
from fastapi.responses import JSONResponse
from fastapi import HTTPException, status, Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from typing import cast
import uuid

from app.schemas import user_schema
from app.core.database import AsyncSession
from app.dependencies import get_current_user, get_db, require_admin
from app.core.security import hash_password, verify_password
from app.models import User

router = APIRouter(prefix="/api/user", tags=["user"])

@router.get("/", response_model=user_schema.UserOut, status_code=status.HTTP_200_OK)
async def get_user_profile(current_user: User = Depends(get_current_user)):
    # print("Headers at /api/user : ", request.headers)
    # query_params = request.query_params
    # print("COOKIES at /api/user :", request.cookies)
    # body = await request.json() if request.method == "POST" else None
    # return {
    #     "current_user": current_user,
    #     "headers": headers,
    #     "query_params": query_params,
    #     "cookies": cookies,
    #     "body": body,
    # }
    return current_user


@router.delete("/", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    try:
        await session.delete(current_user)
        await session.commit()
        # return {"message": "Account deleted successfully."}
    except IntegrityError:
        # Catch integrity error (e.g., foreign key constraint violation)
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete user due to linked records."
        )
    except Exception as e:
        # Catch all other exceptions
        await session.rollback()
        # logging.exception("Failed to delete user")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete user, please try again!"
        )


@router.patch("/", response_model=user_schema.UpdateProfileResponse, status_code=status.HTTP_200_OK)
async def update_profile(
    updated_user_data: user_schema.UserPatch,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await session.execute(
        select(User).where(User.id == current_user.id)
    )
    fetched_user = result.scalar_one_or_none()
    
    if not fetched_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found!")

    if updated_user_data.username:
        # check if username exists
        result = await session.execute(
            select(User).where(User.username == updated_user_data.username)
        )
        existing_user = result.scalar_one_or_none()
        if existing_user:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username is already taken!")
        
        fetched_user.username = updated_user_data.username

    if updated_user_data.email:
        # Check if new email is already taken
        result = await session.execute(
            select(User).where(User.email == updated_user_data.email)
        )
        existing_user = result.scalar_one_or_none()
        # Make sure the email isn't used by a different user
        if existing_user:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email is already taken!")
        
        fetched_user.email = updated_user_data.email

    # Update password if old_password is provided
    if updated_user_data.old_password:
        # Verify old password
        if not verify_password(updated_user_data.old_password, fetched_user.hashed_password):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Incorrect old password!")

        # Hash the new password before saving it
        # Use cast(str, ...) to tell the type checker "this is now a string."
        # And, not None, as is in the schema- Optional[str].
        # Since, hash_password() doesn't accept None.
        fetched_user.hashed_password = await hash_password(cast(str, updated_user_data.new_password))

        # DO NOT UPDATE ROLE HERE, SINCE ONLY ADMIN CAN CHANGE IT
    try:
        await session.commit()
        await session.refresh(fetched_user)

    except Exception as e:
        await session.rollback()
        # print("e:: ", e)
        raise HTTPException(status_code=500, detail="Failed to update user information")
    
    return {
        "message": "Profile updated successfully.",
        "status_code": status.HTTP_200_OK,
        "user": fetched_user
    }
    

@router.patch("/{user_id}/role", status_code=status.HTTP_200_OK, dependencies=[Depends(require_admin)])
async def change_user_role(user_id: uuid.UUID, updated_role_data: user_schema.RoleUpdate, session: AsyncSession = Depends(get_db)):
    user = (await session.execute(select(User).where(User.id == user_id))).scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found!")

    # Change user role
    if user.role is not None: # and updated_role_data.role is not None:
        user.role = updated_role_data.role

    try:
        await session.commit()
        await session.refresh(user)
        return user
    
    except Exception as e:
        await session.rollback()
        # print("e:: ", e)
        raise HTTPException(status_code=500, detail="Failed to update user information")


# @router.get("/all", response_model=list[user_schema.UserOut], dependencies=[Depends(get_current_user)])
@router.get("/all", response_model=list[user_schema.UserOut], dependencies=[Depends(require_admin)])
async def get_all_users(session: AsyncSession = Depends(get_db)):
    return (await session.execute(select(User))).scalars().all()


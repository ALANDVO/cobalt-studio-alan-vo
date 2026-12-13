"""HTTP routes for projects and Node pin resolutions."""

from __future__ import annotations
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Request, Depends, status

from app.core.version import product_version
from app.core.update_plan import make_update_plan, plan_description
from app.core.oidc_auth import oidc_current_user, oidc_optional_user
from app.models.schemas import (
    UpdatePlanIn,
    UpdatePlanOut,
    BinaryCheckIn,
    BinaryInfoOut,
    HealthOut,
    ProjectIn,
    ProjectOut,
    ProjectPage,
    ResolutionIn,
    ResolutionOut,
    ResolutionPage,
    VersionOut,
)
from app.services.store import CatalogRejected, NoPinRejected, add_resolution, create_project, get_project, get_resolution, list_projects, list_resolutions

router = APIRouter()
_STATUSES = {"satisfied", "missing", "invalid", "incompatible"}


# ---------------------------------------------------------------------------
# Health and version are always public
# ---------------------------------------------------------------------------

@router.get("/api/health", response_model=HealthOut)
def health() -> HealthOut:
    return HealthOut(status="ok")


@router.get("/api/version", response_model=VersionOut)
def version() -> VersionOut:
    return VersionOut(version=product_version())


# ---------------------------------------------------------------------------
# OIDC auth dependency
# ---------------------------------------------------------------------------

def require_oidc_auth(user: dict = Depends(oidc_current_user)) -> dict:
    """FastAPI dependency that forces OIDC authentication."""
    return user


def optional_oidc_user(request: Request) -> Optional[dict]:
    """FastAPI dependency that optionally checks OIDC auth."""
    return oidc_optional_user(request)


# ---------------------------------------------------------------------------
# Project routes – protected: require OIDC
# ---------------------------------------------------------------------------

@router.post("/api/projects", response_model=ProjectOut, status_code=201)
def post_project(
    body: ProjectIn,
    request: Request,
    user: dict = Depends(require_oidc_auth),
) -> ProjectOut:
    """Create a new project. OIDC authenticated operator only."""
    return ProjectOut(**create_project(request.app.state.database_path, body))


@router.get("/api/projects", response_model=ProjectPage)
def get_projects(
    request: Request,
    user: dict = Depends(require_oidc_auth),
    q: str = Query(default="", max_length=80),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ProjectPage:
    """List projects. OIDC authenticated operator only."""
    return ProjectPage(**list_projects(request.app.state.database_path, q, limit, offset))


@router.get("/api/projects/{project_id}", response_model=ProjectOut)
def get_one_project(project_id: int, request: Request, user: dict = Depends(require_oidc_auth)) -> ProjectOut:
    """Get one project. OIDC authenticated operator only."""
    project = get_project(request.app.state.database_path, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return ProjectOut(**project)


@router.post("/api/projects/{project_id}/resolutions", response_model=ResolutionOut, status_code=201)
def post_resolution(
    project_id: int,
    body: ResolutionIn,
    request: Request,
    user: dict = Depends(require_oidc_auth),
) -> ResolutionOut:
    """Create a resolution for a project. OIDC authenticated operator only."""
    try:
        stored = add_resolution(request.app.state.database_path, project_id, body)
    except KeyError:
        raise HTTPException(status_code=404, detail="Project not found.") from None
    except CatalogRejected as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except NoPinRejected as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    return ResolutionOut(**stored)


@router.get("/api/projects/{project_id}/resolutions", response_model=ResolutionPage)
def get_resolutions(
    project_id: int,
    request: Request,
    user: dict = Depends(require_oidc_auth),
    status: str = Query(default=""),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ResolutionPage:
    """List resolutions for a project. OIDC authenticated operator only."""
    if status and status not in _STATUSES:
        raise HTTPException(status_code=422, detail="Status filter must be satisfied, missing, or invalid.")
    page = list_resolutions(request.app.state.database_path, project_id, status, limit, offset)
    if page is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return ResolutionPage(**page)


@router.get("/api/resolutions/{resolution_id}", response_model=ResolutionOut)
def get_one_resolution(resolution_id: int, request: Request, user: dict = Depends(require_oidc_auth)) -> ResolutionOut:
    """Get one resolution. OIDC authenticated operator only."""
    stored = get_resolution(request.app.state.database_path, resolution_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Resolution not found.")
    return ResolutionOut(**stored)


@router.post("/api/binary/check", response_model=list[BinaryInfoOut])
def check_binaries(body: BinaryCheckIn, request: Request) -> list[BinaryInfoOut]:
    from app.core.binary import check_installed_binaries

    results = check_installed_binaries(body.installed, body.base_path)
    return [
        BinaryInfoOut(
            version=version,
            path=info.path,
            architecture=info.architecture,
            format=info.format,
            interpreter=info.interpreter,
            compatible=info.compatible,
            reason=info.reason,
        )
        for version, info in results.items()
    ]


@router.post("/api/update-plan", response_model=UpdatePlanOut)
def post_update_plan(body: UpdatePlanIn, request: Request) -> UpdatePlanOut:
    plan = make_update_plan(body.tag, leave_installed=body.leave_installed)
    return UpdatePlanOut(plan=plan, description=plan_description(plan))

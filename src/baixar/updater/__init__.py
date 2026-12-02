"""Cross-platform GitHub Release auto-updater and in-app notification popup."""

from baixar.updater.checker import (
    AppReleaseInfo,
    AppUpdateCheckWorker,
    is_newer_version,
    parse_version_tuple,
    select_release_asset,
)
from baixar.updater.installer import (
    AppUpdateDownloadWorker,
    relaunch_updated_binary,
    resolve_self_update_target,
)


def __getattr__(name: str):
    if name == "AppUpdateController":
        from baixar.updater.controller import AppUpdateController

        return AppUpdateController
    if name == "AppUpdateDialog":
        from baixar.updater.dialog import AppUpdateDialog

        return AppUpdateDialog
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "AppReleaseInfo",
    "AppUpdateCheckWorker",
    "AppUpdateController",
    "AppUpdateDialog",
    "AppUpdateDownloadWorker",
    "is_newer_version",
    "parse_version_tuple",
    "relaunch_updated_binary",
    "resolve_self_update_target",
    "select_release_asset",
]

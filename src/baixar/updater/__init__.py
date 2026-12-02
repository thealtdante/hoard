"""Cross-platform GitHub Release auto-updater and in-app notification popup."""

from baixar.updater.checker import (
    AppReleaseInfo,
    AppUpdateCheckWorker,
    is_newer_version,
    parse_version_tuple,
    select_release_asset,
)
from baixar.updater.controller import AppUpdateController
from baixar.updater.dialog import AppUpdateDialog
from baixar.updater.installer import (
    AppUpdateDownloadWorker,
    relaunch_updated_binary,
    resolve_self_update_target,
)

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

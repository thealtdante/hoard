"""Cross-platform dependency detection and installation capability."""

from baixar.deps.checker import DEPENDENCY_SPECS, check_dependency
from baixar.deps.types import DepResult, DepSpec, DepStatus
from baixar.deps.updater import YtDlpUpdateCheckWorker, YtDlpUpdateWorker
from baixar.deps.worker import DepCheckWorker, DepInstallWorker, QuickCheckWorker

__all__ = [
    "DEPENDENCY_SPECS",
    "DepCheckWorker",
    "DepInstallWorker",
    "DepResult",
    "DepSpec",
    "DepStatus",
    "QuickCheckWorker",
    "YtDlpUpdateCheckWorker",
    "YtDlpUpdateWorker",
    "check_dependency",
]

"""Background Qt worker executing CTFd crawls off the GUI thread."""

from __future__ import annotations

import threading

from PySide6.QtCore import QObject, Signal, Slot

from ..crawler import crawl_ctfd
from ..ctfd_client import CrawlCancelledError, CTFdClient, CTFdError, redact_secret
from ..models import CrawlConfig


class CrawlWorker(QObject):
    """QThread-compatible crawl runner forwarding safe signals to MainWindow."""

    progress_updated = Signal(int, int, str)
    challenge_updated = Signal(str, str, str, int)
    log_emitted = Signal(str)
    crawl_finished = Signal(object)
    crawl_failed = Signal(str)
    crawl_cancelled = Signal()

    def __init__(
        self,
        config: CrawlConfig,
        cancel_event: threading.Event,
        *,
        base_backoff_seconds: float = 1.0,
    ) -> None:
        super().__init__()
        self._config = config
        self._cancel_event = cancel_event
        self._base_backoff = base_backoff_seconds

    @Slot()
    def run(self) -> None:
        try:
            with CTFdClient(
                self._config.base_url,
                self._config.credential,
                cancel_event=self._cancel_event,
                on_log=self.log_emitted.emit,
                base_backoff_seconds=self._base_backoff,
            ) as client:
                summary = crawl_ctfd(
                    self._config,
                    client=client,
                    cancel_event=self._cancel_event,
                    on_progress=self.progress_updated.emit,
                    on_challenge=self.challenge_updated.emit,
                    on_log=self.log_emitted.emit,
                )
            self.crawl_finished.emit(summary)
        except CrawlCancelledError:
            self.crawl_cancelled.emit()
        except (CTFdError, ValueError, OSError) as exc:
            self.crawl_failed.emit(redact_secret(str(exc), self._config.credential))
        except Exception as exc:  # pragma: no cover - defensive UI boundary
            self.crawl_failed.emit(
                redact_secret(f"Unexpected error: {type(exc).__name__}: {exc}", self._config.credential)
            )

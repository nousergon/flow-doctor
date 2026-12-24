"""Slack webhook notification backend."""

from __future__ import annotations

import json
import logging
import sys
from typing import Optional
from urllib.request import Request, urlopen

from flow_doctor.core.models import Diagnosis, Report
from flow_doctor.notify.base import Notifier, detail_lines, severity_emoji

_logger = logging.getLogger("flow_doctor")


class SlackNotifier(Notifier):
    """Send alerts via Slack incoming webhook."""

    def __init__(self, webhook_url: str, channel: Optional[str] = None) -> None:
        self.webhook_url = webhook_url
        self.channel = channel

    def send(
        self,
        report: Report,
        flow_name: str,
        diagnosis: Optional[Diagnosis] = None,
    ) -> Optional[str]:
        self.last_error = None
        try:
            text = self._format_message(report, flow_name, diagnosis)
            payload = {"text": text}
            if self.channel:
                payload["channel"] = self.channel

            data = json.dumps(payload).encode("utf-8")
            req = Request(
                self.webhook_url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(req, timeout=10) as resp:
                if resp.status == 200:
                    # Return channel (if set) or a generic "slack" target.
                    # We don't return the full webhook_url because it's
                    # a secret that shouldn't be persisted to the DB.
                    return self.channel or "slack"
                self.last_error = f"Slack webhook returned HTTP {resp.status}"
                _logger.critical(
                    "flow-doctor Slack webhook returned HTTP %s", resp.status,
                )
                return None
        except Exception as e:
            self.last_error = f"{type(e).__name__}: {e}"
            _logger.critical(
                "flow-doctor Slack notification failed: %s", e, exc_info=True,
            )
            print(f"[flow-doctor] Slack notification failed: {e}", file=sys.stderr)
            return None

    @staticmethod
    def _format_message(
        report: Report,
        flow_name: str,
        diagnosis: Optional[Diagnosis] = None,
    ) -> str:
        lines = [
            f"{severity_emoji(report)} *[{report.severity.upper()}] {flow_name}*",
            "",
        ]
        if report.error_type:
            lines.append(f"*Error:* `{report.error_type}: {report.error_message}`")
        else:
            lines.append(f"*Message:* {report.error_message}")

        lines += detail_lines(report, diagnosis)
        return "\n".join(lines)

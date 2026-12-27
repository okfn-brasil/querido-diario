from datetime import date, timedelta
from types import SimpleNamespace
from unittest import SkipTest

import pytest
from scrapy.settings import Settings
from spidermon.data import Data

from gazette import monitors

MAX_DAYS = 7
TODAY = date.today()


class FakeAPIClient:
    """Answers like the API: only job stats created since the given date."""

    def __init__(self, executions):
        self.executions = executions

    def get_job_stats(self, spider_name, since_date):
        return [
            {"stats": stats}
            for executed_at, stats in self.executions
            if executed_at >= since_date
        ]


@pytest.fixture
def run_monitor(monkeypatch):
    def _run(executions, stats):
        monkeypatch.setattr(
            monitors,
            "api_client_from_settings",
            lambda settings: FakeAPIClient(executions),
        )
        monitor = monitors.ComparisonBetweenSpiderExecutionsMonitor(
            methodName="test_days_without_gazettes"
        )
        crawler = SimpleNamespace(
            settings=Settings({"QUERIDODIARIO_MAX_DAYS_WITHOUT_GAZETTES": MAX_DAYS})
        )
        monitor.data = Data(
            {
                "stats": stats,
                "crawler": crawler,
                "spider": SimpleNamespace(name="uf_municipio"),
            }
        )
        monitor.test_days_without_gazettes()

    return _run


def test_days_without_gazettes_is_skipped_in_the_first_execution(run_monitor):
    with pytest.raises(SkipTest, match="First execution"):
        run_monitor(executions=[], stats={})


def test_days_without_gazettes_passes_when_first_execution_has_items(run_monitor):
    run_monitor(executions=[], stats={"item_scraped_count": 1})


def test_days_without_gazettes_fails_when_recent_executions_have_no_items(run_monitor):
    executions = [(TODAY - timedelta(days=1), {})]

    with pytest.raises(AssertionError, match="No gazettes scraped in the last 7 days"):
        run_monitor(executions, stats={})


def test_days_without_gazettes_fails_when_only_old_executions_exist(run_monitor):
    executions = [(TODAY - timedelta(days=30), {"item_scraped_count": 5})]

    with pytest.raises(AssertionError, match="No gazettes scraped in the last 7 days"):
        run_monitor(executions, stats={})


def test_days_without_gazettes_passes_when_recent_executions_have_items(run_monitor):
    executions = [(TODAY - timedelta(days=1), {"item_scraped_count": 5})]

    run_monitor(executions, stats={})

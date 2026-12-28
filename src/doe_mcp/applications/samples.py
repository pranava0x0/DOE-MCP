"""Fixed recorded or simulated application presets, each retaining its mode."""
from __future__ import annotations

from . import geothermal, dockets, energy_assumptions, forecast, forecast_panel, gcam, research_linkage, weather, weather_points
from .bundle import Run

APPLICATIONS = ("forecast-benchmark", "weather-package", weather_points.NAME, "docket-tracker", gcam.NAME, "research-linkage", forecast_panel.NAME, "energy-assumptions", geothermal.NAME)


async def recorded_sample(ctx, name: str, fixtures: list[dict] | None = None) -> tuple[dict, dict[str, bytes]]:
    """Return a preset bundle before export, preserving the original envelopes.

    Data, scores and CSVs are deterministic. Replay retrieval clocks and
    execution request IDs describe this invocation and are not capture times.
    """
    if name == forecast_panel.NAME:
        return forecast_panel.simulation_sample()
    run = Run(ctx, name, "recorded", fixtures)
    if name == geothermal.NAME:
        files = await geothermal.build(run)
    elif name == "forecast-benchmark":
        files = await forecast.build(run, payload=None, timezone_name=None, intervals=24)
    elif name == "weather-package":
        files = await weather.build(run, latitude=35.9313, longitude=-84.3104,
                                    start="2024-12-26", end="2024-12-31", variables="tmax")
    elif name == weather_points.NAME:
        files = await weather_points.build(run)
    elif name == "docket-tracker":
        files = await dockets.build(run, query="", docket="", since="", until="",
                                    document_type="NOTICE", rows=5, page_budget=2)
    elif name == gcam.NAME:
        files = await gcam.build(run)
    elif name == "research-linkage":
        files = await research_linkage.build(run)
    elif name == "energy-assumptions":
        files = await energy_assumptions.build(run)
    else:
        raise ValueError("unknown application sample")
    return run.report, files

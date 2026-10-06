"""One-case stdio MCP server: the clinical observation tools and the history Gatekeeper."""

import argparse
import json
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from .gatekeeper import Gatekeeper
from .imaging_catalog import list_imaging as catalog
from .tools import ClinicalTools, Observations


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path)
    parser.add_argument("--gatekeeper-endpoint", help="Model server that picks history sentences; keywords if absent")
    parser.add_argument("--gatekeeper-model")
    parser.add_argument("--benchmark", choices=["standard", "sdbench"], default="standard")
    parser.add_argument("--variant", default="no_budget")
    parser.add_argument("--budget", type=float)
    parser.add_argument("--no-synthetic", action="store_true")
    args = parser.parse_args()
    if args.benchmark == "sdbench":
        return serve_sdbench(args)
    tools = ClinicalTools(Observations(**json.loads(args.observations.read_text())))
    gatekeeper = Gatekeeper(tools.case.history, args.gatekeeper_endpoint, args.gatekeeper_model)
    mcp = FastMCP("clinical-observations")

    @mcp.tool()
    def physical_examination() -> str:
        """Perform the physical examination and return the recorded findings."""
        return tools.physical_examination()

    @mcp.tool()
    def laboratory_tests(tests: list[str]) -> dict:
        """Request named laboratory tests or panels (e.g. CBC, BMP, CMP, LFTs,
        Urinalysis, Lipase, WBC, CRP). Return recorded values and reference ranges.
        Unavailable tests are not normal results. Use suggested catalog names to
        correct an unrecognized request; do not assume a missing test was done.
        """
        return tools.laboratory_tests(tests)

    @mcp.tool()
    def imaging(region: str, modality: str) -> dict:
        """Request an imaging report for a region (e.g. Abdomen, Chest) and
        modality (CT, Ultrasound, Radiograph, MRI, MRCP, ERCP). Each repeat request
        returns the next matching report in dataset order, if available.
        """
        return tools.imaging(region, modality)

    # To disable ask_question or list_imaging, comment out that tool AND remove its name from
    # ALLOWED_TOOLS in patch.py (sessions stop if the served tools differ from that set).
    @mcp.tool()
    def ask_question(question: str) -> dict:
        """Ask one question about the patient's history (symptoms, onset, course,
        past history, medications, social history). The answer is copied from the
        recorded history; "Not documented" means the record does not say.
        """
        return gatekeeper.ask(question)

    # To disable list_imaging, comment out this tool AND remove "mcp__clinical__list_imaging"
    # from ALLOWED_TOOLS in patch.py: sessions stop if the served tools differ from that set.
    @mcp.tool()
    def list_imaging() -> dict:
        """List the imaging studies recorded for this patient: region, modality and
        number of reports. Request any of them with the imaging tool using the same
        region and modality. An empty list means no imaging was recorded.
        """
        return catalog(tools.case)

    mcp.run(transport="stdio")


def serve_sdbench(args) -> None:
    """SDBench mode: the agent can only ask questions and order tests through the Gatekeeper."""
    from ..sdbench.environment import SDBenchCase
    case = SDBenchCase(Observations(**json.loads(args.observations.read_text())),
                       args.observations.parent / "sdbench-log.jsonl", args.gatekeeper_endpoint,
                       args.gatekeeper_model, args.variant, args.budget, not args.no_synthetic)
    mcp = FastMCP("clinical-observations")

    @mcp.tool()
    def ask_question(question: str) -> dict:
        """Ask the patient or the examining physician one specific question about the history or
        the physical examination."""
        return case.ask_question(question)

    @mcp.tool()
    def order_test(test: str) -> dict:
        """Order one specific diagnostic test by name (a laboratory test, or imaging with modality
        and body region, e.g. "CT abdomen and pelvis with contrast")."""
        return case.order_test(test)

    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

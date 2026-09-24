#!/usr/bin/env python3
"""Record the context-dependent output cap in the installed Harness binary.

This reads embedded JavaScript for provenance; it does not patch the runtime.
It deliberately fails if the inspected signatures differ from this report.
"""
import argparse
import hashlib
import json
import mmap
from pathlib import Path


def inspect(binary):
    signatures = {
        "context_safety_tokens": b"const CONTEXT_SAFETY_TOKENS = 4096;",
        "minimum_output_tokens": b"const MIN_MAX_TOKENS = 1;",
        "clamp": b"function clampMaxTokensToContext(model, context, maxTokens)",
        "context_allowance": b"model.contextWindow - estimateContextTokens(context).tokens - CONTEXT_SAFETY_TOKENS",
        "clamp_return": b"return Math.min(maxTokens, Math.max(MIN_MAX_TOKENS, available));",
        "adapter_uses_simple_stream": b"snapshot.models.streamSimple(model, context,",
    }
    with binary.open("rb") as stream:
        with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data:
            offsets = {name: data.find(value) for name, value in signatures.items()}
            if any(value < 0 for value in offsets.values()):
                raise ValueError(
                    "Runtime differs from the inspected implementation; review before publishing"
                )
            digest = hashlib.sha256(data).hexdigest()
    return {
        "runtime_distribution": "deepseek-harness-runtime-bin",
        "recorded_original_run_version": "0.1.5rc1",
        "binary_sha256": digest,
        "embedded_signature_byte_offsets": offsets,
        "clamp_formula": "min(configured_max_tokens, max(1, context_window - estimated_context_tokens - 4096))",
        "configured_context_window": 16384,
        "configured_max_tokens": 4096,
        "interpretation": "The adapter can reduce the effective generation allowance as input grows. Original traces do not retain the per-request HTTP max_tokens field. The formula and final seven-output-token length stop are consistent with a reduced allowance, but do not directly measure that request parameter.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-bin", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(inspect(args.runtime_bin), indent=2) + "\n")


if __name__ == "__main__":
    main()

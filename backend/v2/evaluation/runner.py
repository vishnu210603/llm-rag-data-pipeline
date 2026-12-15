# import argparse
# import json
# import time
# from datetime import datetime, timezone
# from backend.v2.config import DATA_DIR
# from backend.v2.evaluation.benchmark_cases import CASES
# from backend.v2.evaluation.ground_truth import verify_snapshot
# from backend.v2.evaluation.validators import validate_rows

# def main():
#     parser = argparse.ArgumentParser()
#     parser.add_argument('--limit',type=int,default=3)
#     parser.add_argument('--mode',choices=['sql','agent'],default='sql')
#     args = parser.parse_args()
#     if not 1 <= args.limit <= len(CASES):
#         parser.error('limit must be between 1 and 10')
#     snapshot = json.loads(json.dumps(verify_snapshot(), default=str))
#     if args.mode == 'sql':
#         from backend.v2.intelligence.sql_engine import sql_engine
#         execute = sql_engine.execute
#     else:
#         from backend.v2.intelligence.agent import agent
#         execute = agent.execute
#     results = []
#     for name, question, columns, expected in CASES[:args.limit]:
#         start = time.perf_counter()
#         try:
#             result = execute(question)
#             candidates = [result] if args.mode == 'sql' else [e for e in result.get('evidence',[]) if e.get('tool') == 'execute_sql']
#             checks = [validate_rows(e.get('rows',[]),columns,expected) for e in candidates if e.get('status') == 'success']
#             passed = any(c[0] for c in checks)
#             entry = {'case':name,'passed':passed,'checks':checks,'status':result.get('status'),'citation_passed':result.get('citation_validation',{}).get('passed'),'sql_evidence':candidates}
#         except Exception as exc:
#             entry = {'case':name,'passed':False,'error_type':type(exc).__name__}
#         entry['seconds'] = round(time.perf_counter()-start,4)
#         results.append(entry)
#         print(name, 'PASS' if entry['passed'] else 'FAIL', entry['seconds'], 's', flush=True)
#     report = {'mode':args.mode,'snapshot':snapshot,'passed':sum(r['passed'] for r in results),'total':len(results),'results':results}
#     directory = DATA_DIR / 'evaluation'
#     directory.mkdir(parents=True,exist_ok=True)
#     path = directory / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')+'.json')
#     path.write_text(json.dumps(report,indent=2,default=str),encoding='utf-8')
#     print(f"Passed {report['passed']}/{report['total']} | Report: {path}")

# if __name__ == '__main__':
#     main()



import argparse
import json
import time

from datetime import datetime, timezone

from backend.v2.config import DATA_DIR
from backend.v2.evaluation.benchmark_cases import CASES
from backend.v2.evaluation.ground_truth import verify_snapshot
from backend.v2.evaluation.validators import validate_rows


def classify_result(result, candidates, checks):

    errors = [
        str(item.get("error", ""))
        + " "
        + str(item.get("error_type", ""))
        for item in [result, *candidates]
    ]

    errors.append(str(result.get("agent_error", "")))

    if any(check[0] for check in checks):
        return "PASS"

    if any(
        marker in error
        for error in errors
        for marker in (
            "RateLimitError",
            "GatewayUnavailable"
        )
    ):
        return "RATE_LIMITED"

    if checks:
        return "ACCURACY_FAILURE"

    return "EXECUTION_FAILURE"


def summarize(results, planned):

    passed = sum(
        r["classification"] == "PASS"
        for r in results
    )

    inaccurate = sum(
        r["classification"] == "ACCURACY_FAILURE"
        for r in results
    )

    rate_limited = sum(
        r["classification"] == "RATE_LIMITED"
        for r in results
    )

    execution_failures = sum(
        r["classification"] == "EXECUTION_FAILURE"
        for r in results
    )

    evaluated = passed + inaccurate

    citation_results = [
        r["citation_passed"]
        for r in results
        if r.get("citation_passed") is not None
        and r["classification"] in {
            "PASS", "ACCURACY_FAILURE"
        }
    ]

    return {
        "planned": planned,
        "attempted": len(results),
        "not_attempted": planned - len(results),
        "passed": passed,
        "accuracy_failures": inaccurate,
        "rate_limited": rate_limited,
        "execution_failures": execution_failures,

        "analytical_accuracy_pct": round(
            100 * passed / evaluated, 2
        ) if evaluated else None,

        "execution_reliability_pct": round(
            100 * evaluated / len(results), 2
        ) if results else None,

        "citation_pass_rate_pct": round(
            100 * sum(citation_results)
            / len(citation_results), 2
        ) if citation_results else None,

        "average_success_latency_seconds": round(
            sum(
                r["seconds"] for r in results
                if r["classification"] == "PASS"
            ) / passed, 4
        ) if passed else None
    }


def save_report(path, report):

    temporary = path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            report,
            indent=2,
            default=str
        ),
        encoding="utf-8"
    )

    temporary.replace(path)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--mode",
        choices=["sql", "agent"],
        default="sql"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=len(CASES)
    )

    parser.add_argument(
        "--cases",
        nargs="+",
        default=None
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=15
    )

    parser.add_argument(
        "--resume",
        default=None
    )

    parser.add_argument(
        "--continue-on-rate-limit",
        action="store_true"
    )

    args = parser.parse_args()

    if not 1 <= args.limit <= len(CASES):
        parser.error("Invalid benchmark limit")

    if args.delay < 0:
        parser.error("Delay cannot be negative")

    snapshot = json.loads(
    json.dumps(
        verify_snapshot(),
        default=str
    )
)

    selected = list(CASES)

    if args.resume:

        from pathlib import Path

        previous = json.loads(
            Path(args.resume).read_text(
                encoding="utf-8"
            )
        )

        if previous.get("mode") != args.mode:
            parser.error("Previous report mode differs")

        if previous.get("snapshot") != snapshot:
            parser.error("Dataset snapshot differs")

        previous_passes = {
            r["case"]
            for r in previous["results"]
            if r.get("passed")
        }

        selected = [
            case for case in selected
            if case[0] not in previous_passes
        ]

    if args.cases:

        known = {case[0] for case in CASES}
        unknown = set(args.cases) - known

        if unknown:
            parser.error(
                f"Unknown cases: {sorted(unknown)}"
            )

        selected = [
            case for case in selected
            if case[0] in args.cases
        ]

    selected = selected[:args.limit]

    if args.mode == "sql":

        from backend.v2.intelligence.sql_engine import (
            sql_engine
        )

        execute = sql_engine.execute

    else:

        from backend.v2.intelligence.agent import agent

        execute = agent.execute

    directory = DATA_DIR / "evaluation"
    directory.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%S%f")

    path = directory / f"{timestamp}.json"

    results = []

    report = {
        "mode": args.mode,
        "snapshot": snapshot,
        "selected_cases": [
            case[0] for case in selected
        ],
        "delay_seconds": args.delay,
        "resumed_from": args.resume,
        "results": results
    }

    print("Mode:", args.mode)
    print("Selected cases:", len(selected))
    print("Request delay:", args.delay, "seconds")
    print("Report:", path)

    for index, case in enumerate(selected):

        name, question, columns, expected = case

        if index > 0 and args.delay:
            print(
                f"Waiting {args.delay}s...",
                flush=True
            )
            time.sleep(args.delay)

        start = time.perf_counter()

        try:

            result = execute(question)

            candidates = (
                [result]
                if args.mode == "sql"
                else [
                    e for e in result.get("evidence", [])
                    if e.get("tool") == "execute_sql"
                ]
            )

            checks = [
                validate_rows(
                    e.get("rows", []),
                    columns,
                    expected
                )
                for e in candidates
                if e.get("status") == "success"
            ]

            classification = classify_result(
                result,
                candidates,
                checks
            )

            entry = {
                "case": name,
                "passed": classification == "PASS",
                "classification": classification,
                "checks": checks,
                "status": result.get("status"),
                "agent_error": result.get("agent_error"),
                "citation_passed": result.get(
                    "citation_validation", {}
                ).get("passed"),
                "llm_usage": result.get("llm_usage"),
                "sql_evidence": candidates
            }

        except Exception as exc:

            error_type = type(exc).__name__

            entry = {
                "case": name,
                "passed": False,
                "classification": (
                    "RATE_LIMITED"
                    if error_type in {"RateLimitError", "GatewayUnavailable"}
                    else "EXECUTION_FAILURE"
                ),
                "error_type": error_type
            }

        entry["seconds"] = round(
            time.perf_counter() - start, 4
        )

        results.append(entry)

        report["summary"] = summarize(
            results,
            len(selected)
        )

        report["passed"] = report["summary"]["passed"]
        report["total"] = len(results)

        save_report(path, report)

        print(
            name,
            entry["classification"],
            entry["seconds"],
            "s",
            flush=True
        )

        if (
            entry["classification"] == "RATE_LIMITED"
            and not args.continue_on_rate_limit
        ):

            print(
                "Rate limit detected. "
                "Stopping to preserve API quota."
            )

            break

    report["summary"] = summarize(
        results,
        len(selected)
    )

    report["passed"] = report["summary"]["passed"]
    report["total"] = len(results)

    save_report(path, report)

    print("\nBENCHMARK SUMMARY")

    print(json.dumps(
        report["summary"],
        indent=2
    ))

    print("\nReport:", path)


if __name__ == "__main__":
    main()


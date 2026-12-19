import textwrap

WIDTH = 76

_trace = {
    "before": "-",
    "tool_ran": False,
    "after": "-",
}
_summary = []


def reset_trace() -> None:
    _trace.clear()
    _trace.update({"before": "-", "tool_ran": False, "after": "-"})


def _print_block(stage: str, value: str, label: str = "") -> None:
    if label:
        head = f"[{stage}]" if stage else ""
        prefix = f"  {head:<16} {label:<10}: "
    else:
        prefix = f"  {stage:<16}: "

    indent = " " * len(prefix)
    lines = []

    for para in str(value).strip().splitlines() or [""]:
        clean = para.strip()
        if not clean:
            if lines:
                lines.append("")
            continue
        lines.append(
            textwrap.fill(
                clean,
                width=WIDTH,
                initial_indent=prefix if not lines else indent,
                subsequent_indent=indent,
                break_long_words=False,
                break_on_hyphens=False,
            )
        )

    print("\n".join(lines) if lines else prefix.rstrip(), flush=True)


def show_banner(agent_name: str, user_id: str, session_id: str) -> None:
    _summary.clear()
    print(flush=True)
    print("=" * WIDTH, flush=True)
    print("  GOOGLE ADK - TOOL CALLBACKS DEMO (HOTEL ROOM PRICING)", flush=True)
    print(f"  Agent: {agent_name} | User: {user_id} | Session: {session_id}", flush=True)
    print("=" * WIDTH, flush=True)


def show_case_header(index: int, total: int, title: str, query: str) -> None:
    print(f"\n[CASE {index}/{total}] {title}", flush=True)
    print("-" * WIDTH, flush=True)
    _print_block("USER", query)
    print(flush=True)


def show_llm_call(name: str, args: dict | None) -> None:
    safe_args = dict(args) if args else {}
    _print_block("1. LLM CALL", f"{name}({safe_args})", label="Call")


def show_before(
    args: dict,
    rule: str,
    action: str,
    result: dict | None = None,
    new_args: dict | None = None,
) -> None:
    _trace["before"] = action
    _print_block("2. BEFORE_TOOL", str(dict(args)), label="Args in")
    _print_block("", rule, label="Rule")

    if action == "SKIP":
        _print_block("", str(result), label="Returned")
        _print_block("3. ACTUAL TOOL", "SKIPPED (get_room_price did not run)", label="Status")
    elif action == "MODIFY":
        _print_block("", str(dict(new_args or {})), label="Args out")
        _print_block("", "None (allow tool with modified args)", label="Returned")
    else:
        _print_block("", "None (allow normal tool execution)", label="Returned")


def show_tool(room_type: str, result: dict) -> None:
    _trace["tool_ran"] = True
    _print_block("3. ACTUAL TOOL", f"EXECUTED with room_type='{room_type}'", label="Status")
    _print_block("", str(result), label="Output")


def show_after(
    args: dict,
    tool_response: dict,
    rule: str,
    action: str,
    new_response: dict | None = None,
) -> None:
    _trace["after"] = action
    source = (
        "actual tool (get_room_price)"
        if _trace["tool_ran"]
        else "before_tool dict (actual tool skipped)"
    )

    _print_block("4. AFTER_TOOL", source, label="Source")
    _print_block("", str(dict(args)), label="Args seen")
    _print_block("", str(tool_response), label="Got")
    _print_block("", rule, label="Rule")

    if action == "OVERRIDE":
        _print_block("", str(new_response), label="New out")
    else:
        _print_block("", "None (kept response unchanged)", label="Returned")


def show_to_llm(response: dict | None) -> None:
    safe_response = dict(response) if response else {}
    _print_block("5. TO LLM", str(safe_response), label="Data")


def show_case_footer(
    final_text: str,
    elapsed: float,
    takeaway: str,
    is_error: bool = False,
) -> None:
    print(flush=True)
    _print_block("ERROR" if is_error else "AGENT", final_text)
    _print_block("TIME", f"{elapsed:.2f}s")
    _print_block("TAKEAWAY", takeaway)


def record_case(index: int, room: str, status: str, elapsed: float) -> None:
    _summary.append(
        {
            "case": f"Case {index}",
            "room": room,
            "before": _trace["before"],
            "tool_ran": "YES" if _trace["tool_ran"] else "NO",
            "after": _trace["after"],
            "status": status,
            "time": elapsed,
        }
    )


def show_summary() -> None:
    total_time = sum(row["time"] for row in _summary)
    completed = sum(1 for row in _summary if row["status"] == "DONE")

    print(flush=True)
    print("=" * WIDTH, flush=True)
    print("  EXECUTION SUMMARY (ACTUAL RUNTIME TRACE)", flush=True)
    print("-" * WIDTH, flush=True)
    print(
        f"  {'Case':<7} {'Room':<10} {'Before':<8} {'Tool Ran':<9} "
        f"{'After':<10} {'Status':<7} {'Time':>8}",
        flush=True,
    )
    print(
        f"  {'-' * 7} {'-' * 10} {'-' * 8} {'-' * 9} "
        f"{'-' * 10} {'-' * 7} {'-' * 8}",
        flush=True,
    )
    for row in _summary:
        print(
            f"  {row['case']:<7} {row['room']:<10} {row['before']:<8} "
            f"{row['tool_ran']:<9} {row['after']:<10} {row['status']:<7} "
            f"{row['time']:>7.2f}s",
            flush=True,
        )
    print("-" * WIDTH, flush=True)
    print(f"  Total Time: {total_time:.2f}s | Completed: {completed}/{len(_summary)}", flush=True)
    print("=" * WIDTH, flush=True)
    print(flush=True)
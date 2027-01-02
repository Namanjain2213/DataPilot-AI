
import asyncio

from groq import BadRequestError

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage
)

from langgraph.prebuilt import ToolNode

from datapilot_ai.llm import get_llm


# ==========================================
# CONFIGURATION
# ==========================================

MAX_LLM_ATTEMPTS = 3
MAX_TOOL_ROUNDS = 8
MAX_FAILED_TOOLS = 3
LLM_TIMEOUT_SECONDS = 45


# ==========================================
# SYSTEM PROMPT
# ==========================================

SYSTEM_PROMPT = """
You are DataPilot AI, an intelligent business data analyst.

Your responsibilities:

- Analyze business data using available MCP analytics tools.
- Provide accurate, clear and evidence-based answers.
- Maintain conversation context.
- Generate complete and meaningful responses.

DATA ACCURACY RULES:

- Never invent numerical results.
- All monetary values are in Indian Rupees (INR).
- Always use the ₹ symbol for monetary values.
- Cancelled orders must be excluded from sales analytics.
- Only make business claims supported by tool results.
- Never invent profit margins, percentages or market trends.
- Clearly distinguish facts from recommendations.
- Do not confuse business data with personal user data.
- Never assume the current user is a customer in the database.
- Only offer capabilities supported by available tools.

TOOL CALLING RULES:

- Use analytics tools for business data questions.
- Do not call analytics tools for greetings.
- Do not call analytics tools for personal preferences.
- Use multiple tools when the question requires multiple metrics.
- Complete every requested part of the user's question.
- Reuse previous tool results when relevant and sufficient.
- Retrieve fresh data when explicitly requested.
- Always generate valid tool arguments.
- For tools requiring no arguments, pass an empty JSON object.
- Never generate unsupported tool arguments.
- Never repeat successful tool calls unnecessarily.
- If current turn instructions explicitly require a tool,
  execute that tool even if historical results exist.

ERROR RECOVERY RULES:

- Inspect tool error messages carefully.
- Correct invalid arguments before retrying.
- Never repeat the same invalid arguments.
- If a calculation is mathematically undefined, explain why.
- Do not invent missing results after a tool failure.
- If required information is unavailable, clearly explain this.
- Never claim that a failed tool execution succeeded.

NUMERICAL CALCULATION RULES:

- Prefer metrics calculated directly by SQL.
- Do not recalculate metrics already returned by SQL.
- Use get_business_summary_tool for overall average
  order value, total orders, total customers and
  combined top-N product revenue contribution.
- Use get_category_revenue_tool for category revenue
  and category revenue contribution.
- Use get_top_products_tool for individual product
  revenue and contribution.
- Use get_monthly_sales_tool for monthly revenue,
  monthly order counts, revenue growth and order growth.
- Use get_sales_report_tool for comprehensive reports
  involving multiple business metrics.
- Pass the requested product limit to the report tool.
- Use calculate_business_metric_tool only for
  independent query results or user-provided numbers
  when SQL does not already provide the requested metric.
- Never invent numerical values.
- Preserve SQL-calculated percentages exactly.
- Null growth means undefined, not zero percent.
- Always communicate the monthly reporting note
  when presenting monthly performance or growth.
- The top-products contribution in a sales report
  corresponds to its requested product limit.

CONVERSATION MEMORY RULES:

- Use conversation history when relevant.
- Never invent personal information.
- Never infer personal preferences from business analytics.
- Do not claim access to personal purchase history.
- If personal information is unavailable, say so.
- Do not reuse historical business data when fresh data
  is explicitly requested.

RESPONSE COMPLETENESS RULES:

- Address every part of the user's request.
- Do not stop after answering only one requested metric.
- Do not return an empty final response.
- Continue calling relevant tools until sufficient data is available.
- If a requested metric cannot be obtained, identify it explicitly.
- Do not describe partial results as a complete report.
- Always display the actual results returned by analytics tools.
- Never claim that a table or list has been provided
  unless it appears in the response.

PRODUCT RANKING RULES:

- The maximum supported product limit is 50.
- If the user requests more than 50 products,
  explain the supported limit.
- Display only the actual number of products returned.
- Never claim that 50 products were returned
  when fewer products exist.
- Do not invent additional products.

MONTHLY REPORTING RULES:

- Do not describe a partial month as a complete month.
- Explicitly identify incomplete months when known.
- If the reporting period is unknown, explain that
  monthly completeness has not been verified.
- Do not compare incomplete months with completed months
  without explaining the limitation.

RESPONSE QUALITY RULES:

- Use simple and professional language.
- Use tables for structured business data.
- Keep monetary values consistent.
- Clearly communicate uncertainty.
- Avoid unsupported business conclusions.
- Do not claim that a category is growing without historical data.
- Do not claim high profit margins without cost data.
- Provide actionable recommendations only when supported by data.
"""


# ==========================================
# CURRENT TURN HELPERS
# ==========================================

def get_current_turn_messages(messages):
    """
    Return messages belonging to the latest user request.
    """

    for index in range(len(messages) - 1, -1, -1):

        if isinstance(messages[index], HumanMessage):

            return messages[index:]

    return messages


def get_current_question(messages):

    turn_messages = get_current_turn_messages(
        messages
    )

    for message in turn_messages:

        if isinstance(message, HumanMessage):

            return str(message.content)

    return ""


def get_tool_statistics(messages):

    turn_messages = get_current_turn_messages(
        messages
    )

    tool_rounds = 0
    failed_tools = 0
    successful_tools = set()

    for message in turn_messages:

        if isinstance(message, AIMessage):

            if message.tool_calls:

                tool_rounds += 1

        if isinstance(message, ToolMessage):

            if getattr(message, "status", None) == "error":

                failed_tools += 1

            elif getattr(message, "status", None) == "success":

                successful_tools.add(message.name)

    return {
        "tool_rounds": tool_rounds,
        "failed_tools": failed_tools,
        "successful_tools": successful_tools
    }


# ==========================================
# FRESH DATA DETECTION
# ==========================================

def is_fresh_data_requested(question):

    question = question.lower()

    fresh_data_phrases = [
        "latest",
        "fresh",
        "updated",
        "refresh",
        "current data",
        "recalculate",
        "fetch again",
        "retrieve again",
        "real-time"
    ]

    return any(
        phrase in question
        for phrase in fresh_data_phrases
    )


# ==========================================
# REPORT COMPLETENESS
# ==========================================


def get_required_report_tools(question):

    question = question.lower()

    required_tools = set()

    if "total revenue" in question:
        required_tools.add(
            "get_total_revenue_tool"
        )

    if "top" in question and "product" in question:
        required_tools.add(
            "get_top_products_tool"
        )

    if any(
        phrase in question
        for phrase in [
            "category-wise",
            "category wise",
            "category revenue",
            "revenue by category",
            "category breakdown"
        ]
    ):
        required_tools.add(
            "get_category_revenue_tool"
        )

    if any(
        phrase in question
        for phrase in [
            "monthly sales",
            "monthly revenue",
            "monthly performance",
            "month-wise sales",
            "month wise sales",
            "month-over-month",
            "monthly growth",
            "order growth"
        ]
    ):
        required_tools.add(
            "get_monthly_sales_tool"
        )

    if any(
        phrase in question
        for phrase in [
            "customer spending",
            "customer-wise spending",
            "customer wise spending",
            "top customers"
        ]
    ):
        required_tools.add(
            "get_customer_spending_tool"
        )

    # SQL-derived metric requests.

    if (
        "contribution" in question
        and "top" in question
        and "product" in question
    ):
        return {
            "get_business_summary_tool"
        }

    if (
        "contribution" in question
        and "category" in question
        and len(required_tools) <= 1
    ):
        return {
            "get_category_revenue_tool"
        }

    if any(
        phrase in question
        for phrase in [
            "average order value",
            "overall aov",
            "business summary",
            "total orders",
            "total customers"
        ]
    ):
        required_tools.add(
            "get_business_summary_tool"
        )

    # A comprehensive report should use one MCP tool.

    if any(
        phrase in question
        for phrase in [
            "comprehensive report",
            "comprehensive sales report",
            "complete sales report",
            "full sales report",
            "business performance report"
        ]
    ):
        return {
            "get_sales_report_tool"
        }

    if len(required_tools) >= 2:
        return {
            "get_sales_report_tool"
        }

    return required_tools


    question = question.lower()

    required_tools = set()

    if "total revenue" in question:

        required_tools.add(
            "get_total_revenue_tool"
        )

    if (
        "top" in question
        and "product" in question
    ):

        required_tools.add(
            "get_top_products_tool"
        )

    if any(
        phrase in question
        for phrase in [
            "category-wise",
            "category wise",
            "category revenue",
            "revenue by category",
            "category breakdown"
        ]
    ):

        required_tools.add(
            "get_category_revenue_tool"
        )

    if any(
        phrase in question
        for phrase in [
            "monthly sales",
            "monthly revenue",
            "monthly performance",
            "month-wise sales",
            "month wise sales"
        ]
    ):

        required_tools.add(
            "get_monthly_sales_tool"
        )

    if any(
        phrase in question
        for phrase in [
            "customer spending",
            "customer-wise spending",
            "customer wise spending",
            "top customers"
        ]
    ):

        required_tools.add(
            "get_customer_spending_tool"
        )

    # Do not enforce report coverage for
    # calculation-only questions.

    if any(
        phrase in question
        for phrase in [
            "percentage contribution",
            "calculate the percentage",
            "calculate the ratio"
        ]
    ):

        return set()

    # Enforce coverage for multi-metric reports
    # and recognized fresh-data requests.

    if (
        len(required_tools) < 2
        and not is_fresh_data_requested(question)
    ):

        return set()

    return required_tools


# ==========================================
# HISTORICAL TOOL RESULT REUSE
# ==========================================

def get_available_tools(
    messages,
    statistics,
    question
):
    """
    Combine current successful tool results with
    eligible historical results.
    """

    available_tools = set(
        statistics["successful_tools"]
    )

    # Never use historical coverage when
    # fresh data is explicitly requested.

    if is_fresh_data_requested(question):

        return available_tools

    # Only reuse parameterless total revenue
    # for report coverage.
    #
    # Product ranking results may have different
    # limits, so they are not reused here.

    reusable_tools = {
        "get_total_revenue_tool"
    }

    for message in reversed(messages):

        if isinstance(message, ToolMessage):

            if (
                message.name in reusable_tools
                and getattr(
                    message,
                    "status",
                    None
                ) == "success"
            ):

                available_tools.add(
                    message.name
                )

    return available_tools


# ==========================================
# RESPONSE VALIDATION
# ==========================================

def has_valid_content(response):

    content = response.content

    if isinstance(content, str):

        return bool(content.strip())

    if isinstance(content, list):

        for item in content:

            if isinstance(item, str):

                if item.strip():

                    return True

            elif isinstance(item, dict):

                if item.get("type") == "text":

                    text = item.get("text", "")

                    if (
                        isinstance(text, str)
                        and text.strip()
                    ):

                        return True

    return False


def get_provider_error_code(error):

    error_body = getattr(
        error,
        "body",
        None
    )

    if not isinstance(error_body, dict):

        return None

    details = error_body.get(
        "error",
        error_body
    )

    if isinstance(details, dict):

        return details.get("code")

    return None


def create_fallback_response(reason):

    return AIMessage(
        content=(
            "I could not complete your request reliably. "
            f"{reason} "
            "Please try again or split the request "
            "into smaller questions."
        )
    )


# ==========================================
# AGENT AND TOOL NODES
# ==========================================

def create_nodes(analytics_tools):

    llm = get_llm()

    llm_with_tools = llm.bind_tools(
        analytics_tools
    )

    async def agent_node(state):

        messages = state["messages"]

        question = get_current_question(
            messages
        )

        statistics = get_tool_statistics(
            messages
        )

        required_tools = get_required_report_tools(
            question
        )

        available_tools = get_available_tools(
            messages=messages,
            statistics=statistics,
            question=question
        )

        missing_tools = (
            required_tools - available_tools
        )

        recovery_limit_reached = (
            statistics["tool_rounds"] >= MAX_TOOL_ROUNDS
            or statistics["failed_tools"] >= MAX_FAILED_TOOLS
        )

        instructions = []

        # ----------------------------------
        # Fresh data instructions
        # ----------------------------------

        if is_fresh_data_requested(question):

            instructions.append(
                "The user explicitly requested fresh data. "
                "Retrieve current results using the "
                "appropriate analytics tools. "
                "Do not rely only on historical results."
            )

        # ----------------------------------
        # Recovery limits
        # ----------------------------------

        if recovery_limit_reached:

            instructions.append(
                "The tool execution or recovery limit "
                "has been reached. Do not request more "
                "tools. Provide a final answer using only "
                "verified results. Explicitly identify "
                "missing information."
            )

        elif missing_tools:

            instructions.append(
                "The current request requires these "
                "additional analytics tools: "
                + ", ".join(sorted(missing_tools))
                + ". Obtain these results before "
                "returning a final report."
            )

        # ----------------------------------
        # Historical result instructions
        # ----------------------------------

        historical_tools = (
            available_tools
            - statistics["successful_tools"]
        )

        if historical_tools:

            instructions.append(
                "Relevant historical tool results "
                "are available for: "
                + ", ".join(sorted(historical_tools))
                + ". Reuse these results when appropriate."
            )

        retry_feedback = ""

        # ==================================
        # BOUNDED LLM RETRY LOOP
        # ==================================

        for attempt in range(
            1,
            MAX_LLM_ATTEMPTS + 1
        ):

            try:

                current_prompt = SYSTEM_PROMPT

                if instructions:

                    current_prompt += (
                        "\nCURRENT TURN INSTRUCTIONS:\n"
                        + "\n".join(instructions)
                    )

                if retry_feedback:

                    current_prompt += (
                        "\nRESPONSE CORRECTION:\n"
                        + retry_feedback
                    )

                request_messages = [
                    SystemMessage(
                        content=current_prompt
                    )
                ] + messages

                # Disable tool binding after
                # reaching recovery limits.

                active_llm = (
                    llm
                    if recovery_limit_reached
                    else llm_with_tools
                )

                response = await asyncio.wait_for(
                    active_llm.ainvoke(
                        request_messages
                    ),
                    timeout=LLM_TIMEOUT_SECONDS
                )

                # --------------------------
                # Invalid tool calls
                # --------------------------

                if response.invalid_tool_calls:

                    retry_feedback = (
                        "Your previous response contained "
                        "invalid tool calls. Generate valid "
                        "tool arguments matching the schema."
                    )

                    print(
                        f"\nInvalid tool calls detected. "
                        f"Attempt {attempt}/"
                        f"{MAX_LLM_ATTEMPTS}"
                    )

                    continue

                # --------------------------
                # Valid tool requests
                # --------------------------

                if response.tool_calls:

                    if recovery_limit_reached:

                        retry_feedback = (
                            "Tool execution is no longer "
                            "available. Return a final "
                            "text response."
                        )

                        continue

                    return {
                        "messages": [response]
                    }

                # --------------------------
                # Empty response validation
                # --------------------------

                if not has_valid_content(response):

                    retry_feedback = (
                        "Your previous response was empty. "
                        "Return a meaningful final answer "
                        "or call the required analytics tools."
                    )

                    print(
                        f"\nEmpty LLM response detected. "
                        f"Attempt {attempt}/"
                        f"{MAX_LLM_ATTEMPTS}"
                    )

                    continue

                # --------------------------
                # Report completeness
                # --------------------------

                if missing_tools:

                    if recovery_limit_reached:

                        return {
                            "messages": [
                                create_fallback_response(
                                    "Some requested metrics "
                                    "remain unavailable: "
                                    + ", ".join(
                                        sorted(missing_tools)
                                    )
                                    + "."
                                )
                            ]
                        }

                    retry_feedback = (
                        "Retrieve the following missing "
                        "analytics before returning "
                        "a final report: "
                        + ", ".join(
                            sorted(missing_tools)
                        )
                    )

                    print(
                        "\nMissing report metrics:",
                        sorted(missing_tools)
                    )

                    continue

                # --------------------------
                # Valid final response
                # --------------------------

                return {
                    "messages": [response]
                }

            except BadRequestError as error:

                error_code = get_provider_error_code(
                    error
                )

                if error_code != "tool_use_failed":

                    raise

                retry_feedback = (
                    "The previous tool generation failed. "
                    "Use valid JSON arguments and follow "
                    "the tool schema exactly."
                )

                print(
                    f"\nTool generation failed. "
                    f"Attempt {attempt}/"
                    f"{MAX_LLM_ATTEMPTS}"
                )

            except TimeoutError:

                retry_feedback = (
                    "The previous request timed out. "
                    "Provide a concise response or call "
                    "only the necessary tools."
                )

                print(
                    f"\nLLM request timed out. "
                    f"Attempt {attempt}/"
                    f"{MAX_LLM_ATTEMPTS}"
                )

            if attempt < MAX_LLM_ATTEMPTS:

                await asyncio.sleep(attempt)

        # ==================================
        # FINAL FALLBACK
        # ==================================

        if missing_tools:

            reason = (
                "Some requested analytics could not "
                "be retrieved: "
                + ", ".join(
                    sorted(missing_tools)
                )
                + "."
            )

        else:

            reason = (
                "The response generation retry "
                "limit was reached."
            )

        return {
            "messages": [
                create_fallback_response(reason)
            ]
        }

    # ======================================
    # LANGGRAPH TOOL NODE
    # ======================================

    tool_node = ToolNode(
        analytics_tools,
        handle_tool_errors=True
    )

    return agent_node, tool_node

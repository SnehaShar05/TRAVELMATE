
import logging
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv


# ==================================================
# 1. LOAD COFORGE CONFIGURATION
# ==================================================

# Project root: C:\TRAVELMATE
PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE)

API_URL = (
    os.getenv("LLM_API_URL")
    or os.getenv("API_URL")
)

API_KEY = (
    os.getenv("LLM_API_KEY")
    or os.getenv("API_KEY")
)

MODEL_NAME = (
    os.getenv("LLM_MODEL_NAME")
    or os.getenv("MODEL_NAME")
    or "gpt-5-mini"
)


# ==================================================
# 2. CONFIGURATION
# ==================================================

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 4
REQUEST_TIMEOUT = 60

TRANSIENT_STATUS_CODES = {
    429, 500, 502, 503, 504
}

TRANSIENT_400_MARKER = (
    "unexpected error occurred while generating"
)


# ==================================================
# 3. CUSTOM EMPTY RESPONSE EXCEPTION
# ==================================================

class EmptyModelResponseError(ValueError):
    """Raised when the API returns a response with no text content."""

    def __init__(self, finish_reason, usage):
        self.finish_reason = finish_reason
        self.usage = usage

        super().__init__(
            "The AI model returned empty content. "
            f"Finish reason: {finish_reason}"
        )


# ==================================================
# 4. VALIDATE CONFIGURATION
# ==================================================

def validate_configuration() -> None:

    if not API_URL:
        raise ValueError(
            "LLM_API_URL (or API_URL) not found in root .env"
        )

    if not API_KEY:
        raise ValueError(
            "LLM_API_KEY (or API_KEY) not found in root .env"
        )

    if not MODEL_NAME:
        raise ValueError(
            "LLM_MODEL_NAME (or MODEL_NAME) not configured."
        )


# ==================================================
# 5. CHECK TEMPORARY API ERRORS
# ==================================================

def _is_transient(response: requests.Response) -> bool:

    if response.status_code in TRANSIENT_STATUS_CODES:
        return True

    if (
        response.status_code == 400
        and TRANSIENT_400_MARKER in response.text.lower()
    ):
        return True

    return False


# ==================================================
# 6. EXTRACT RESPONSE CONTENT + DIAGNOSTICS
# ==================================================

def _extract_answer(data: dict, attempt: int) -> str:
    """
    Extract generated text from the Coforge API response.

    Supports:
    - Standard chat-completion string content
    - Content-block list responses

    Logs response structure without exposing generated
    reasoning or API credentials.
    """

    if not isinstance(data, dict):
        raise ValueError(
            "API returned an unexpected response format."
        )

    choices = data.get("choices", [])

    if not isinstance(choices, list) or not choices:

        logger.error(
            "No choices returned. Attempt %d/%d. "
            "Response keys: %s",
            attempt,
            MAX_ATTEMPTS,
            list(data.keys())
        )

        raise ValueError(
            "Coforge API returned no choices."
        )

    first_choice = choices[0]

    if not isinstance(first_choice, dict):
        raise ValueError(
            "Unexpected choice format returned by API."
        )

    message = first_choice.get("message", {})

    if not isinstance(message, dict):
        raise ValueError(
            "Unexpected message format returned by API."
        )

    content = message.get("content")
    usage = data.get("usage")
    finish_reason = first_choice.get("finish_reason")

    # Additional diagnostic fields
    reasoning = message.get("reasoning_content")
    tool_calls = message.get("tool_calls")
    refusal = message.get("refusal")

    logger.info(
        "COFORGE RESPONSE DIAGNOSTICS | Attempt: %d/%d",
        attempt,
        MAX_ATTEMPTS
    )

    logger.info(
        "Response keys: %s",
        list(data.keys())
    )

    logger.info(
        "Choice keys: %s",
        list(first_choice.keys())
    )

    logger.info(
        "Message keys: %s",
        list(message.keys())
    )

    logger.info(
        "Finish reason: %s",
        finish_reason
    )

    logger.info(
        "Content type: %s",
        type(content).__name__
    )

    logger.info(
        "Content length: %d",
        len(content.strip())
        if isinstance(content, str)
        else 0
    )

    logger.info(
        "Reasoning content type: %s | Length: %d",
        type(reasoning).__name__,
        len(reasoning)
        if isinstance(reasoning, str)
        else 0
    )

    logger.info(
        "Refusal present: %s",
        bool(refusal)
    )

    logger.info(
        "Tool calls count: %d",
        len(tool_calls)
        if isinstance(tool_calls, list)
        else 0
    )

    logger.info(
        "Usage: %s",
        usage
    )

    # ------------------------------------------
    # Extract standard string response
    # ------------------------------------------

    if isinstance(content, str):

        answer = content.strip()

    # ------------------------------------------
    # Extract content-block response
    # ------------------------------------------

    elif isinstance(content, list):

        answer_parts = []

        for item in content:

            if not isinstance(item, dict):
                continue

            if item.get("type") == "text":

                text = item.get("text", "")

                if isinstance(text, str) and text.strip():
                    answer_parts.append(text.strip())

        answer = "\n".join(answer_parts)

    else:
        answer = ""

    # ------------------------------------------
    # Empty response detection
    # ------------------------------------------

    if not answer:

        raise EmptyModelResponseError(
            finish_reason=finish_reason,
            usage=usage
        )

    return answer


# ==================================================
# 7. SEND REQUEST WITH RETRY
# ==================================================

def _post_with_retry(payload: dict) -> str:
    """
    Send the Coforge request with retry support.

    Retries:
    - Connection failures
    - Timeout errors
    - Configured transient HTTP errors
    - HTTP 200 responses containing empty AI content

    Returns immediately when valid text is received.
    """

    validate_configuration()

    headers = {
        "Content-Type": "application/json",
        "X-API-KEY": API_KEY
    }

    for attempt in range(1, MAX_ATTEMPTS + 1):

        last_attempt = attempt == MAX_ATTEMPTS

        try:

            response = requests.post(
                API_URL,
                headers=headers,
                json=payload,
                timeout=REQUEST_TIMEOUT
            )

            # ------------------------------------------
            # HTTP SUCCESS
            # ------------------------------------------

            if response.ok:

                try:
                    data = response.json()

                except ValueError as error:

                    raise ValueError(
                        "Coforge API returned invalid JSON."
                    ) from error

                try:

                    answer = _extract_answer(
                        data=data,
                        attempt=attempt
                    )

                    # Valid answer: return immediately
                    return answer

                except EmptyModelResponseError as error:

                    if last_attempt:

                        logger.error(
                            "Coforge returned empty content after "
                            "%d attempts. Final finish_reason=%s, "
                            "usage=%s",
                            MAX_ATTEMPTS,
                            error.finish_reason,
                            error.usage
                        )

                        raise

                    wait_time = 2 ** (attempt - 1)

                    logger.warning(
                        "Coforge returned HTTP 200 but empty content. "
                        "Attempt %d/%d. Finish reason: %s. "
                        "Usage: %s. Retrying in %d seconds.",
                        attempt,
                        MAX_ATTEMPTS,
                        error.finish_reason,
                        error.usage,
                        wait_time
                    )

                    time.sleep(wait_time)
                    continue

            # ------------------------------------------
            # HTTP FAILURE
            # ------------------------------------------

            if _is_transient(response) and not last_attempt:

                wait_time = 2 ** (attempt - 1)

                logger.warning(
                    "Coforge API temporary failure. "
                    "HTTP %s. Attempt %d/%d. "
                    "Retrying in %d seconds.",
                    response.status_code,
                    attempt,
                    MAX_ATTEMPTS,
                    wait_time
                )

                time.sleep(wait_time)
                continue

            response.raise_for_status()

        except (
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError
        ) as error:

            if last_attempt:
                raise

            wait_time = 2 ** (attempt - 1)

            logger.warning(
                "Coforge API connection failure. "
                "Attempt %d/%d. Error: %s. "
                "Retrying in %d seconds.",
                attempt,
                MAX_ATTEMPTS,
                error,
                wait_time
            )

            time.sleep(wait_time)
            continue

    raise RuntimeError(
        "Coforge API request failed after all retry attempts."
    )


# ==================================================
# 8. GENERATE LLM COMPLETION
# ==================================================

def generate_completion(
    prompt: str,
    temperature: float = 0.3,
    top_p: float = 0.9,
    max_tokens: int = 1000
) -> str:
    """
    Send a prompt to the Coforge chat API and
    return the generated answer.
    """

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    if max_tokens <= 0:
        raise ValueError("max_tokens must be positive.")

    # Existing request payload preserved
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "user",
                "content": prompt.strip()
            }
        ],
        "temperature": temperature,
        "top_p": top_p,
        "max_tokens": max_tokens
    }

    try:

        return _post_with_retry(payload)

    except requests.exceptions.Timeout as error:

        raise RuntimeError(
            "Coforge AI API request timed out after retries."
        ) from error

    except requests.exceptions.HTTPError as error:

        failed_response = error.response

        status_code = (
            failed_response.status_code
            if failed_response is not None
            else "Unknown"
        )

        error_details = (
            failed_response.text[:1000]
            if failed_response is not None
            else str(error)
        )

        raise RuntimeError(
            f"Coforge AI API returned HTTP {status_code}: "
            f"{error_details}"
        ) from error

    except requests.exceptions.RequestException as error:

        raise RuntimeError(
            f"Could not connect to Coforge AI API: {error}"
        ) from error

    except (KeyError, IndexError, TypeError, ValueError) as error:

        raise RuntimeError(
            f"Unexpected response from Coforge AI API: {error}"
        ) from error

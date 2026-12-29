from config import OPENAI_API_KEY


class ChatbotConfigurationError(RuntimeError):
    """Raised when the chatbot's API credentials are unavailable."""


class ChatbotDependencyError(RuntimeError):
    """Raised when the OpenAI SDK is not installed."""


class ChatbotRequestError(RuntimeError):
    """Raised when the OpenAI request fails."""


def get_response(messages):
    if not OPENAI_API_KEY:
        raise ChatbotConfigurationError("OPENAI_API_KEY is not configured.")

    try:
        from openai import OpenAI, OpenAIError
    except ModuleNotFoundError as error:
        if error.name != "openai":
            raise
        raise ChatbotDependencyError("Install the openai package to use chat.") from error

    try:
        response = OpenAI(api_key=OPENAI_API_KEY).chat.completions.create(
            model="gpt-5.5",
            messages=[
                {
                    "role": "system",
                    "content": "Answer the user's questions helpfully and clearly.",
                },
                *messages,
            ],
        )
    except OpenAIError as error:
        raise ChatbotRequestError("The OpenAI chat request failed.") from error

    return response.choices[0].message.content
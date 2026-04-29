# Max tokens for a single API call to Mistral Large
SAFE_TOKEN_LIMIT = 80000
TOKEN_BUFFER = 5000
# Set a safe limit for each chunk to be sent for summarization. This should be less than SAFE_TOKEN_LIMIT.
CHUNK_TOKEN_LIMIT = 85000


MISTRAL_DETAILED_MODEL = "mistral-large-latest"
MISTRAL_SUMMARY_MODEL = "mistral-large-latest"
MISTRAL_API_URL = "https://api.mistral.ai/v1/chat/completions"


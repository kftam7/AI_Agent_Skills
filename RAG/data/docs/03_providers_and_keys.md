# Providers, Keys, and Regions

## Providers used in this repo

| Provider | Chat / generation | Embeddings |
|---|---|---|
| DeepSeek | Yes (`deepseek-chat` / flash family) | No dedicated embeddings API |
| MiniMax | Yes (Chat Completions) | Not used in this lab by default |
| Grok / xAI | Yes | Yes (`POST /v1/embeddings`, model `v1`) when you have a valid key |

## Practical setup for Week 4

- **Generation**: prefer DeepSeek (reliable in this course). MiniMax and Grok are config switches.
- **Embeddings**: default to the lab’s **local hashed TF-IDF vectors** so Day 1 works without a second paid API. Optionally set `EMBEDDING_PROVIDER=xai` if `XAI_API_KEY` works.

## MiniMax region trap

MiniMax Global (`platform.minimax.io` → `api.minimax.io`) and China (`platform.minimaxi.com` → `api.minimaxi.com`) have separate keys. Mismatch yields `401 invalid api key (2049)`.

## Security

Never commit `.env`. Keys stay in environment variables.

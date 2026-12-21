"""Sanitização de conteúdo gerado pelo LLM antes de gravar arquivos."""


def strip_code_fences(content: str) -> str:
    """Remove cercas markdown (```lang ... ```) do início/fim do conteúdo."""
    text = content.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].strip().startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    if not text:
        return ""
    return text if text.endswith("\n") else text + "\n"

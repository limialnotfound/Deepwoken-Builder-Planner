"""Optional local stdio MCP. Uses the same CLI boundary, no independent rules."""
from pathlib import Path


def serve(root: Path, db: Path):
    from mcp.server.fastmcp import FastMCP
    from .cli import parser
    from .automation import execute

    server = FastMCP("deepwoken-site")

    def input_path(value: str) -> Path:
        resolved = (root / value).resolve()
        if not resolved.is_relative_to(root) or not resolved.is_file():
            raise ValueError("arquivo deve existir dentro do projeto")
        return resolved

    @server.tool()
    def site_status() -> dict:
        """Confere a sessão dedicada, sem revelar credenciais."""
        return execute(parser().parse_args(["--root", str(root), "site", "status"]), db)[0]

    @server.tool()
    def site_prepare(build_path: str) -> dict:
        """Valida uma Build e prepara um plano sem alterar o site."""
        result = execute(parser().parse_args(["--root", str(root), "site", "prepare", str(input_path(build_path))]), db)[0]
        result.pop("plan", None)
        return result

    @server.tool()
    def site_apply_draft(build_path: str, allow_unverified: bool = False) -> dict:
        """Aplica e confere um rascunho. Não salva nem publica no serviço."""
        argv = ["--root", str(root), "site", "apply", str(input_path(build_path))]
        if allow_unverified:
            argv.append("--allow-unverified")
        return execute(parser().parse_args(argv), db)[0]

    server.run(transport="stdio")

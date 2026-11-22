# Specs — VS Code companion

Extensão mínima que abre um webview apontando para a web UI local do specs
(servida pelo binário com `specs serve`) e mostra o painel de tasks.

## Rodar a web UI

```sh
specs serve
```

A web UI fica em `http://localhost:7373`.

## Instalar

1. `pnpm install` no monorepo.
2. `pnpm --filter @specs/vscode build` para compilar `dist/extension.js`.
3. No VS Code, rode a extensão com F5 (Extension Development Host) ou
   instale o pacote via `code --install-extension`.

## Comandos

- `Specs: Abrir workspace` — abre o webview com a web UI do specs.
import * as vscode from 'vscode';
import { panelHtml } from './panel';

const WEB_UI_URL = 'http://localhost:7373';

export function activate(context: vscode.ExtensionContext): void {
  context.subscriptions.push(
    vscode.commands.registerCommand('specs.openWorkspace', () => {
      const panel = vscode.window.createWebviewPanel(
        'specs',
        'Specs',
        vscode.ViewColumn.One,
        { enableScripts: true }
      );
      panel.webview.html = panelHtml(WEB_UI_URL);
    })
  );
}

export function deactivate(): void {}
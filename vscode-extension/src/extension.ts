import * as vscode from "vscode";
import { execFile } from "child_process";
import { promisify } from "util";

const execFileAsync = promisify(execFile);

function config() {
  return vscode.workspace.getConfiguration("demandPipeline");
}

async function runDp(args: string[]): Promise<string> {
  const token = config().get<string>("token") ?? "";
  const base = config().get<string>("baseUrl") ?? "http://localhost:8000";
  const { stdout } = await execFileAsync("dp", [...args, "--base", base], {
    env: { ...process.env, DP_TOKEN: token },
  });
  return stdout;
}

export function activate(context: vscode.ExtensionContext) {
  context.subscriptions.push(
    vscode.commands.registerCommand("demandPipeline.whoami", async () => {
      try {
        const out = await runDp(["whoami"]);
        vscode.window.showInformationMessage(out.trim());
      } catch (error) {
        vscode.window.showErrorMessage(`Demand Pipeline: ${error}`);
      }
    }),
    vscode.commands.registerCommand("demandPipeline.evidence", async () => {
      const projectId = await vscode.window.showInputBox({ prompt: "Project ID" });
      if (!projectId) return;
      const runId = await vscode.window.showInputBox({ prompt: "Run ID" });
      if (!runId) return;
      try {
        const out = await runDp([
          "evidence",
          "--project",
          projectId,
          "--run",
          runId,
        ]);
        const doc = await vscode.workspace.openTextDocument({
          content: out,
          language: "json",
        });
        await vscode.window.showTextDocument(doc);
      } catch (error) {
        vscode.window.showErrorMessage(`Demand Pipeline: ${error}`);
      }
    }),
  );
}

export function deactivate() {}

const vscode = require('vscode');
const { execFile } = require('node:child_process');
const { promisify } = require('node:util');
const run = promisify(execFile);

async function show(preview) {
  const { window, workspace } = vscode;
  if (!workspace.isTrusted) return;
  const folders = workspace.workspaceFolders || [];
  if (!folders.length) return window.showErrorMessage('Open a Git repository first.');
  const folder = folders.length === 1 ? folders[0] : await window.showWorkspaceFolderPick();
  if (!folder) return;
  const args = ['.'];
  if (preview) {
    const task = await window.showInputBox({ prompt: 'Describe your coding task' });
    if (!task?.trim()) return;
    const limit = await window.showInputBox({
      prompt: 'Token budget', value: '8000',
      validateInput: value => /^\d+$/.test(value) ? null : 'Enter a nonnegative integer'
    });
    if (!limit) return;
    args.splice(0, 1, 'bundle', '--budget', limit, '--', task);
  }
  try {
    const { stdout } = await run('context-weigh', args, {
      cwd: folder.uri.fsPath, maxBuffer: 8 * 1024 * 1024, timeout: 60000, windowsHide: true
    });
    const doc = await workspace.openTextDocument({ content: stdout, language: 'plaintext' });
    await window.showTextDocument(doc, {preview: true});
  } catch (error) {
    window.showErrorMessage(error.code === 'ENOENT'
      ? 'Install context-weigh on PATH and restart VS Code.'
      : 'Context Weigh failed. Check the Git root, budget and CLI in a terminal.');
  }
}

exports.activate = context => {
  for (const name of ['analyze', 'preview']) {
    context.subscriptions.push(vscode.commands.registerCommand(
      'contextWeigh.' + name, () => show(name === 'preview')
    ));
  }
};

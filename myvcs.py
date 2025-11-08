import sys
import os
import shutil
import hashlib
import difflib
import argparse
from datetime import datetime

class MyVCS:
    """
    Pythonの標準ライブラリのみを使用した、シンプルなバージョン管理システム。
    """
    VCS_DIR = ".myvcs"
    OBJECTS_DIR = os.path.join(VCS_DIR, "objects")
    LOG_FILE = os.path.join(VCS_DIR, "log.txt")
    HEAD_FILE = os.path.join(VCS_DIR, "HEAD")
    SEPARATOR = "\n---\n"

    def __init__(self, path="."):
        """
        VCSオブジェクトを初期化します。

        Args:
            path (str): 作業ディレクトリへのパス。デフォルトは"."です。
        """
        self.work_dir = os.path.abspath(path)
        self.vcs_path = os.path.join(self.work_dir, self.VCS_DIR)
        os.chdir(self.work_dir)

    def _is_vcs_initialized(self):
        """`.myvcs`ディレクトリが存在するかどうかを確認します。"""
        return os.path.isdir(self.vcs_path)

    def _calculate_hash(self, file_path):
        """ファイルのSHA-1ハッシュを計算します。"""
        try:
            with open(file_path, 'rb') as f:
                content = f.read()
                return hashlib.sha1(content).hexdigest()
        except IOError:
            return None

    def _get_tracked_files(self):
        """
        VCSディレクトリを除き、作業ディレクトリ内の全ファイルリストを取得します。

        Returns:
            dict: ファイルパスをキー、ハッシュ値を値とする辞書。
        """
        tracked = {}
        for root, dirs, files in os.walk(self.work_dir):
            if self.vcs_path in os.path.abspath(root):
                continue
            for file in files:
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, self.work_dir)
                file_hash = self._calculate_hash(file_path)
                if file_hash:
                    tracked[rel_path] = file_hash
        return tracked

    def _get_commit_data(self, commit_id):
        """
        指定されたコミットIDのファイルデータをログファイルから取得します。
        """
        if not commit_id or not os.path.exists(self.LOG_FILE):
            return None, None

        with open(self.LOG_FILE, 'r', encoding='utf-8') as f:
            log_content = f.read()

        commits = [c for c in log_content.split(self.SEPARATOR) if c.strip()]

        for commit_str in commits:
            lines = commit_str.strip().splitlines()
            if not lines:
                continue

            header = lines[0]
            if header.startswith(f"commit {commit_id}"):
                full_commit_id = header.split(" ")[1]
                files = {}
                for line in lines[3:]:
                    if line.strip():
                        parts = line.split(None, 1)
                        if len(parts) == 2:
                            file_hash, file_path = parts
                            files[file_path] = file_hash
                return full_commit_id, files
        return None, None

    def _get_head_commit_id(self):
        """HEADファイルから最新のコミットIDを読み込みます。"""
        if not os.path.exists(self.HEAD_FILE):
            return None
        with open(self.HEAD_FILE, 'r') as f:
            return f.read().strip()

    def run_init(self):
        """
        新しいMyVCSリポジトリを初期化します。
        """
        if self._is_vcs_initialized():
            print("このディレクトリは既にMyVCSリポジトリです。")
            return

        os.makedirs(self.vcs_path)
        os.makedirs(os.path.join(self.vcs_path, "objects"))
        open(os.path.join(self.vcs_path, "log.txt"), 'w').close()
        open(os.path.join(self.vcs_path, "HEAD"), 'w').close()
        print(f"空のMyVCSリポジトリを {self.vcs_path} に初期化しました")

    def run_commit(self, message):
        """
        変更をリポジトリにコミットします。
        """
        if not self._is_vcs_initialized():
            print("MyVCSリポジトリではありません。先に 'init' を実行してください。")
            return

        current_files = self._get_tracked_files()
        head_commit_id = self._get_head_commit_id()
        _, last_commit_files = self._get_commit_data(head_commit_id)
        if last_commit_files is None:
            last_commit_files = {}

        changed_files = {fp: fh for fp, fh in current_files.items() if fh != last_commit_files.get(fp)}

        if not changed_files and len(current_files) == len(last_commit_files):
            print("コミットする変更点がありません。作業ディレクトリはクリーンです。")
            return

        for file_path, file_hash in changed_files.items():
            object_path = os.path.join(self.OBJECTS_DIR, file_hash)
            if not os.path.exists(object_path):
                shutil.copy2(file_path, object_path)

        commit_id = datetime.now().strftime('%Y%m%d%H%M%S%f')
        commit_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        log_lines = [
            f"commit {commit_id}",
            f"Date:   {commit_time}",
            f"Message: {message}",
            ""
        ]
        log_lines.extend(f"{file_hash} {file_path}" for file_path, file_hash in sorted(current_files.items()))

        log_entry = "\n".join(log_lines) + self.SEPARATOR

        with open(self.LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(log_entry)

        with open(self.HEAD_FILE, 'w') as f:
            f.write(commit_id)

        print(f"変更をコミットしました [{commit_id[:7]}]: {message}")

    def run_log(self):
        """コミット履歴を表示します。"""
        if not self._is_vcs_initialized():
            print("MyVCSリポジトリではありません。先に 'init' を実行してください。")
            return

        if not os.path.exists(self.LOG_FILE) or os.path.getsize(self.LOG_FILE) == 0:
            print("まだコミットがありません。")
            return

        head_commit_id = self._get_head_commit_id()

        with open(self.LOG_FILE, 'r', encoding='utf-8') as f:
            log_content = f.read()

        commits = [c for c in log_content.split(self.SEPARATOR) if c.strip()]

        for commit_str in reversed(commits):
            lines = commit_str.strip().splitlines()
            if len(lines) >= 3:
                header = lines[0]
                commit_id_in_log = header.split(" ")[1]

                if commit_id_in_log == head_commit_id:
                    print(f"{header} (HEAD)")
                else:
                    print(header)

                print(lines[1])
                print(lines[2])
                print()

    def run_checkout(self, commit_id):
        """
        作業ディレクトリを特定のコミットの状態に復元します。
        """
        if not self._is_vcs_initialized():
            print("MyVCSリポジトリではありません。先に 'init' を実行してください。")
            return

        full_target_id, target_files = self._get_commit_data(commit_id)
        if target_files is None:
            print(f"エラー: コミットID '{commit_id}' が見つかりません。")
            return

        head_commit_id = self._get_head_commit_id()
        _, head_files = self._get_commit_data(head_commit_id) if head_commit_id else (None, {})
        if head_files is None:
            head_files = {}

        all_files = set(target_files.keys()) | set(head_files.keys())

        for file_path in all_files:
            target_hash = target_files.get(file_path)
            head_hash = head_files.get(file_path)

            if target_hash == head_hash:
                continue

            if target_hash is None:
                if os.path.exists(file_path):
                    try:
                        os.remove(file_path)
                    except OSError as e:
                        print(f"ファイル削除エラー {file_path}: {e}")
            else:
                object_path = os.path.join(self.OBJECTS_DIR, target_hash)

                parent_dir = os.path.dirname(file_path)
                if parent_dir and not os.path.exists(parent_dir):
                    os.makedirs(parent_dir)

                try:
                    shutil.copy2(object_path, file_path)
                except FileNotFoundError:
                    print(f"エラー: オブジェクト '{target_hash}' (ファイル '{file_path}' 用) が見つかりません。")

        with open(self.HEAD_FILE, 'w') as f:
            f.write(full_target_id)

        print(f"作業ディレクトリをコミット '{full_target_id[:7]}' の状態に復元しました。")

    def run_diff(self):
        """
        作業ディレクトリと最新のコミット（HEAD）との差分を表示します。
        """
        if not self._is_vcs_initialized():
            print("MyVCSリポジトリではありません。先に 'init' を実行してください。")
            return

        head_commit_id = self._get_head_commit_id()
        if not head_commit_id:
            print("まだコミットがありません。比較対象が存在しません。")
            return

        _, last_commit_files = self._get_commit_data(head_commit_id)
        if last_commit_files is None:
            last_commit_files = {}

        current_files = self._get_tracked_files()

        all_files = sorted(set(last_commit_files.keys()) | set(current_files.keys()))

        has_diff = False
        for file_path in all_files:
            last_hash = last_commit_files.get(file_path)
            current_hash = current_files.get(file_path)

            if last_hash == current_hash:
                continue

            has_diff = True
            print("-" * 50)
            if not last_hash:
                print(f"+++ 新規ファイル: {file_path}\n")
            elif not current_hash:
                print(f"--- 削除されたファイル: {file_path}\n")
            else:
                print(f"~~~ 変更されたファイル: {file_path}\n")

                last_version_path = os.path.join(self.OBJECTS_DIR, last_hash)
                try:
                    with open(last_version_path, 'r', encoding='utf-8', errors='ignore') as f:
                        from_lines = f.readlines()
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        to_lines = f.readlines()

                    diff = difflib.unified_diff(
                        from_lines, to_lines,
                        fromfile=f'a/{file_path} (コミット {head_commit_id[:7]})',
                        tofile=f'b/{file_path} (作業ディレクトリ)'
                    )
                    sys.stdout.writelines(diff)
                    print()
                except FileNotFoundError:
                    print(f"ハッシュ {last_hash} のオブジェクトファイルが見つかりませんでした。")

        if not has_diff:
            print("前回のコミットから変更はありません。")

def main():
    """
    コマンドライン引数を解析し、対応するコマンドを実行するメイン関数。
    """
    parser = argparse.ArgumentParser(description="MyVCS: シンプルなバージョン管理システム。", formatter_class=argparse.RawTextHelpFormatter)
    subparsers = parser.add_subparsers(dest="command", required=True, help="利用可能なコマンド")

    subparsers.add_parser("init", help="カレントディレクトリに新しいリポジトリを初期化します。")
    commit_parser = subparsers.add_parser("commit", help="変更をリポジトリに記録します。")
    commit_parser.add_argument("-m", "--message", required=True, help="コミットメッセージ。")
    subparsers.add_parser("log", help="コミット履歴を表示します。")
    checkout_parser = subparsers.add_parser("checkout", help="特定のコミットからファイルを復元します。")
    checkout_parser.add_argument("commit_id", help="復元したいコミットのID。")
    # --- 修正箇所 ---
    # "add_praser" から "add_parser" に修正
    subparsers.add_parser("diff", help="作業ディレクトリと最新のコミットとの差分を表示します。")

    args = parser.parse_args()
    vcs = MyVCS()

    if args.command == "init":
        vcs.run_init()
    elif args.command == "commit":
        vcs.run_commit(args.message)
    elif args.command == "log":
        vcs.run_log()
    elif args.command == "checkout":
        vcs.run_checkout(args.commit_id)
    elif args.command == "diff":
        vcs.run_diff()

if __name__ == "__main__":
    main()

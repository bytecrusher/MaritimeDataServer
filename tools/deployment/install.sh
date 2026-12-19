#!/usr/bin/env bash
# Run via SSH. The target must already be an initialized MDS installation.
set -euo pipefail
cd "$1"
archive=$2
[[ "$PWD" != / && -f config/config.json && -f public/index.php ]]
for path in config config/config.json .env config.json var var/{log,status,sessions,ota} public public/ota public/ota/bin; do
  [[ ! -L "$path" ]] || { echo "Refusing symlink: $path"; exit 1; }
done
php_bin=
for candidate in "$3" /opt/plesk/php/8.{3,2,1}/bin/php /usr/bin/php php; do
  if command -v "$candidate" >/dev/null; then php_bin=$candidate; break; fi
done
[[ -n "$php_bin" ]]
umask 022
stage=$(mktemp -d "$PWD/.mds-release.XXXXXXXXXX")
backup="$stage/previous"
mkdir "$backup"
moved=()
installed=()
committed=no
finish() {
  result=$?
  trap - EXIT
  # Bash 3 treats empty arrays as unset under nounset.
  set +u
  if [[ $committed != yes ]]; then
    if [[ -d "$backup/public" && -d public/ota/bin ]]; then
      mv public/ota/bin "$backup/public/ota/"
    fi
    for path in "${installed[@]}"; do mv "$path" "$stage/$path"; done
    for path in "${moved[@]}"; do mv "$backup/$path" "$path"; done
  fi
  rm -rf -- "$stage"
  exit "$result"
}
trap finish EXIT
trap 'exit 1' HUP INT TERM
tar -xzf "$archive" -C "$stage"
find "$stage" -name '*.php' -print0 | xargs -0 -n1 "$php_bin" -l >/dev/null
"$php_bin" -r '
  $config = json_decode(file_get_contents("config/config.json"), true);
  if (!filter_var($config["installFinished"] ?? false, FILTER_VALIDATE_BOOLEAN)) {
      fwrite(STDERR, "Installation incomplete\n"); exit(1);
  }
  $root = "public/ota/bin";
  if (!is_dir($root)) exit(0);
  $files = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($root, FilesystemIterator::SKIP_DOTS));
  foreach ($files as $file) {
      $name = substr($file->getPathname(), strlen($root) + 1);
      if ($file->isLink() || !$file->isFile() || !preg_match("~^(?:firmware\\.(?:version|sha256|bin)|V[0-9][A-Za-z0-9._-]*\\.bin|web/(?:[A-Za-z0-9_-][A-Za-z0-9_.-]*/)*[A-Za-z0-9_-][A-Za-z0-9_.-]*\\.(?:bin|css|html|ico|js|json|sha256|tar|txt|version))$~D", $name)) {
          fwrite(STDERR, "Unexpected OTA entry: " . $name . PHP_EOL);
          exit(1);
      }
  }
'
mkdir -p var/{log,status,ota,sessions}
chmod 700 var var/{log,status,ota,sessions}
for file in .env config.json config/config.json; do
  if [[ -f "$file" ]]; then chmod 600 "$file"; fi
done
mkdir "$backup/config"
for path in .htaccess config/.htaccess app bootstrap vendor tools docs public; do
  if [[ -e "$path" || -L "$path" ]]; then
    mv "$path" "$backup/$path"
    moved+=("$path")
  fi
  if [[ -e "$stage/$path" ]]; then
    mv "$stage/$path" "$path"
    installed+=("$path")
  fi
done
if [[ -d "$backup/public/ota/bin" ]]; then
  mv "$backup/public/ota/bin" public/ota/
else
  mkdir public/ota/bin
fi
committed=yes
echo "Netcup release installed."

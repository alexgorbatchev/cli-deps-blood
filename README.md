# CLI dependency management for Blood

An embeddable library for checking external tools and installing verified release assets into a caller-owned directory. Based on [cli-deps for Rust](https://github.com/alexgorbatchev/deps-rust) and its [Go counterpart](https://github.com/alexgorbatchev/godeps).

## Use from Blood

Add the package from GitHub with a full commit SHA and grant `.Fs`, `.Env`, and `.Process` in its dependency entry. Use Blood 0.0.26.

```blood
Dep {
    name: "cli_deps",
    source: .Git { url: "https://github.com/alexgorbatchev/cli-deps-blood.git", rev: "<full commit SHA>" },
    caps: [.Fs, .Env, .Process],
}
```

Pass a `Dependency` with a name, minimum version, optional version arguments, and optional installer. A version check uses `--version` by default. Set `version_args: ["-version"]` for FFmpeg and FFprobe.

| API | Behavior |
| --- | --- |
| `managed_bin_dir(app)` | Resolve an app directory using XDG data home, Windows local app data, or the user's home directory. |
| `verify`, `verify_all` | Read-only checks. Reports carry the selected absolute path, parsed version, minimum and status. A satisfying copy on PATH wins. A satisfying managed copy can fill in for an absent, unreadable or older PATH copy. |
| `executable` | Return the absolute path of the satisfying executable for use in child commands. |
| `ensure(dep, dir, .CheckOnly)` | Return the current report without installing. |
| `ensure(dep, dir, .AllowInstall)` | Install only if the dependency is unsatisfied, then recheck. |
| `install(dep, dir, .AllowInstall)` | Install or replace a dependency, then recheck. |
| `update(dep, dir, .AllowInstall)` | Explicitly update a dependency, even if its current version meets the minimum, then recheck. For a release installer, pass the release you want to install. |
| `latest_tag(channel)` | Resolve the latest release tag from the release-page HEAD redirect. |
| `standard_release`, `yt_dlp_release` | Build a platform-specific release specification for a resolved tag. |
| `meets_minimum`, `version_banner` | Compare numeric, calendar and prerelease versions, and parse common tool banners. Recognized development snapshots satisfy numeric minimums. |

The CLI owns prompts and consent. Pass `.AllowInstall` only after the user grants permission. Both explicit actions return `InstallDenied` with `.CheckOnly`. A package installer uses the first supported package manager on PATH and inherits the current account's privileges. It passes the package name as one argument, without a shell or privilege elevation.

`verify`, `verify_all`, `executable`, `ensure`, `install`, `update` and `latest_tag` accept a final optional `Option<view std.tasks.CancelSource>` argument. Its default is `.None`. Pass `.Some(source)` to opt in and handle `cli_deps.Error.Cancelled` as a separate outcome. Cancellation stops active probes and release subprocesses, including their owned process groups or trees, and discards interrupted staging. File and archive operations check for cancellation between bounded steps. Release activation is an atomic commit after verification and the final probe.

Package updates use Homebrew, DNF, WinGet or Chocolatey's `upgrade` command, APT's `install --only-upgrade`, or pacman's `-S --needed` against its existing package database. On Linux the preference is APT, pacman, then DNF. On Windows it is WinGet, then Chocolatey. Provider failures are returned without trying another manager. A successful action returns the version and path selected by the usual verification rules. Use `install` when a package is missing, since some providers upgrade only installed packages.

Cancellation before package-manager admission prevents launch. Cancellation during the transaction sends SIGTERM to the manager's process group, waits up to five seconds, then kills what remains. The library returns `Cancelled` and skips the final probe. The manager may have changed the system.

For releases, choose a pinned `.Sha256(...)` digest or a `.Manifest("checksums.txt")` asset from the same release. A pinned digest provides independent integrity when obtained through a trusted channel. A release manifest relies on trust in the release publisher. Use an approved release origin. Dependencies on `curl` and `openssl` are resolved through PATH. Production HTTPS uses curl's certificate verification, HTTPS-only redirects and bounded requests. Explicit loopback HTTP supports local fixtures without redirects for asset downloads.

Installers handle raw files, tar.gz and ZIP single executables, and unpacked ZIP trees. Archive paths must be portable relative paths. Directory ZIP installs support contained symbolic links on POSIX. A successful version probe activates one complete generation by atomic selector replacement. Failed installs keep the previous generation active. Existing generations are retained because a caller may still use a returned executable path. Use a managed directory writable only by the current account.

This library exposes explicit executable paths. CLI consumers supply those paths to their subprocesses and choose any child PATH changes they need. Interactive prompts, persistent version caching, and automatic asset-prefix fallback for dependency installers are outside the library's current API.

## Self-update

`self_update(channel, current, executable, cancel)` replaces `executable` with the latest release of `channel` and returns `Current` or `Installed`. It reads the newest tag from the release redirect, then downloads `<repository>_<version>_<os>_<arch>.tar.gz` (`.zip` on Windows), falling back to the executable's own name as the prefix. The new file takes the previous permissions and is renamed over it, so a failure leaves the previous file in place. Releases are not checksum verified. The channel base is HTTPS, or HTTP on a loopback host.

`running_executable()` returns the canonical path of the running program. Both need the `SelfSys` service, so the dependency entry needs `allow_ffi: true`. Windows is unsupported.

## Development

Run `just setup` and `just check` with Blood 0.0.26. Tests use synthetic archives, a loopback HTTP fixture and fixture package managers on an isolated PATH. The POSIX integration tests require Python 3, curl, and OpenSSL. Platform mapping is tested as data, and filesystem/process integration runs on the host.

MIT. See [LICENSE](LICENSE).

# Luau module exports in StyLua

This fork is based on [StyLua 2.7.0](https://github.com/JohnnyMorganz/StyLua/tree/v2.7.0). It supports the [Luau export by value syntax](https://rfcs.luau.org/export-keyword.html) in default and Luau modes.

## Install in VS Code

1. Download a ZIP from [Releases](https://github.com/neilb-dev/StyLua-Beta/releases). Choose `x86_64` for Intel and AMD, or `aarch64` for ARM64 and Apple silicon.
2. Extract the archive and run the included binary with `--version` to confirm the beta version.
3. Install the **StyLua** extension by JohnnyMorganz. Merge the following settings into your VS Code settings, replacing the example path with the absolute path to your executable.

```json
{
    "stylua.styluaPath": "C:/Tools/StyLua-Beta/stylua.exe",
    "stylua.verify": true,
    "[luau]": { "editor.defaultFormatter": "JohnnyMorganz.stylua" }
}
```

Run **Developer: Reload Window** and then **Format Document** in a Luau file. In Luau-only projects, setting `syntax = "Luau"` in `stylua.toml` avoids ambiguities with other Lua versions.

If your version of Luau LSP requires flags for exports, merge `"LuauExportValueSyntax": "true"` and `"LuauExportValueTypecheck": "true"` into `luau-lsp.fflags.override`. The formatter itself needs no flags.

## Example

```luau
export const SCALE = 2
export local offset: number = 1
export function scale(x: number): number
    return x * SCALE + offset
end
```

Use value exports at module scope. Avoid a module-level `return` when exporting values. A return inside a function is fine. Write `export function` directly. An attribute such as `@native` goes before `export`.

## Build and test

Run these commands from this repository with Rust installed.

```sh
cargo build --release --locked --all-features
cargo test --locked --all-features --test test_luau_exports
```

The Windows executable is `target/release/stylua.exe`. The parser is full_moon. Luau LSP handles its own feature flags and type checking independently. Future syntax and unrelated experimental grammar such as user-defined classes may need separate parser and formatter support.

On Windows, seven built-in StyLua language server tests for file paths also fail on the unmodified upstream version. The VS Code StyLua extension uses the command-line formatter over standard input.

## Cloud development and daily checks

Use `neilb-dev/StyLua-Beta` on `main` in Codex Cloud. In an environment with stable Rust and Cargo, run `cargo fetch --locked` during setup. Start with `cargo test --locked --all-features --test test_luau_exports`. Run `cargo fmt --all -- --check` and `cargo test --locked --all-features` before proposing a change.

The [daily compatibility workflow](https://github.com/neilb-dev/StyLua-Beta/actions/workflows/maintenance.yml) runs at 11:23 UTC and supports **Run workflow**. Check the run summary for new releases of StyLua, full_moon, Luau and Luau LSP. Version differences produce warnings. A failing export test, checksum, formatting check or Luau LSP analysis fails the job. The compatibility job has read-only access. Separate jobs report upstream changes and failures when Issues is enabled. See [automation setup](.github/AUTOMATION.md) for optional pull requests, merging and releases.

When reviewing an update, add examples to `tests/test_luau_exports.rs` and extend `tests/fixtures/module-exports.luau` as needed. The workflow reads the StyLua base version and full_moon dependency from Cargo. Update the Luau and Luau LSP baselines in `maintenance.yml` after reviewing their changes.

## Maintainer releases

Pull requests targeting `main`, pushes to `main`, and manual runs test the code and build six downloadable artifacts. The fork keeps upstream workflows inactive in `.github/upstream-workflows`.

For a new beta, update the package version in `Cargo.toml` and `Cargo.lock`, push the change to `main`, and wait for green checks. Push a matching tag such as `v2.7.0-beta.2` at the tested commit. The tag workflow checks the version, repeats the tests and builds, then publishes a GitHub prerelease with the ZIP files and `SHA256SUMS.txt`. No external package registries or extra credentials are required.

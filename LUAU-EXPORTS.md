# Luau module exports in StyLua

This local fork is based on [StyLua 2.7.0](https://github.com/JohnnyMorganz/StyLua/tree/v2.7.0). It supports the [Luau export by value syntax](https://rfcs.luau.org/export-keyword.html) in default and Luau modes. The executable reports the upstream version. Select it by path.

## Try it on Windows

1. In VS Code, open the supplied `VSCode-Demo` folder as a folder. Open `Math.luau`.
2. Press **Shift+Alt+F**. The sample is intentionally unformatted. You should see the function expand onto three lines.
3. To use the fork in another project, merge the demo's `.vscode/settings.json` into that project's settings. Keep existing overrides you need. Update `stylua.styluaPath` if you move the executable. Use an absolute path with forward slashes.
4. Run **Developer: Reload Window** in the command palette. If prompted for a formatter, pick **StyLua** by JohnnyMorganz. Check that the language mode is **Luau**.

The demo uses **StyLua** and **Luau Language Server** by JohnnyMorganz. The formatter reads Luau syntax directly. In a Luau-only project, use `syntax = "Luau"` in `stylua.toml` to avoid ambiguities with other Lua versions. You can also use the default `All` mode.

The demo enables Luau LSP's default flag set and turns off Roblox flag syncing so published values cannot turn features back off. It explicitly enables both export flags. If your project's LSP flags already work, you only need the StyLua and `[luau]` entries. `stylua.verify` adds an output check before the editor replaces the document.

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

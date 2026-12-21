#![cfg(feature = "luau")]

use stylua_lib::{format_code, Config, LuaVersion, OutputVerification, Range};

fn check(input: &str, expected: &str) {
    for syntax in [LuaVersion::All, LuaVersion::Luau] {
        let config = Config {
            syntax,
            ..Config::default()
        };
        for source in [input, expected] {
            let actual = format_code(source, config, None, OutputVerification::Full).unwrap();
            assert_eq!(actual, expected);
        }
    }
}

#[test]
fn exported_generic_function() {
    check(
        "\n-- public\n@native export  function id<T>(x:T):T return x end; -- done",
        "-- public\n@native\nexport function id<T>(x: T): T\n\treturn x\nend -- done\n",
    );
}

#[test]
fn comments_between_declaration_tokens() {
    check(
        "export -- api\nfunction -- getter\nget -- name\n() return 2 end\nexport local -- value\nx=2\nexport const -- copy\ny=x",
        "export -- api\nfunction -- getter\nget -- name\n()\n\treturn 2\nend\nexport local -- value\nx = 2\nexport const -- copy\ny = x\n",
    );
}

#[test]
fn exported_bindings() {
    check(
        "export local a,b:number=1,2; -- pair\nexport const c=a+b\nexport local d:string;",
        "export local a, b: number = 1, 2 -- pair\nexport const c = a + b\nexport local d: string\n",
    );
}

#[test]
fn keep_necessary_semicolons() {
    for keyword in ["local", "const"] {
        check(
            &format!("export {} a=get();\n(print)(a)", keyword),
            &format!("export {} a = get();\n(print)(a)\n", keyword),
        );
    }
}

#[test]
fn module_with_type_exports_and_contextual_identifier() {
    check(
        "export type T=number\nlocal export=1\nexport function read():T return export end",
        "export type T = number\nlocal export = 1\nexport function read(): T\n\treturn export\nend\n",
    );
}

#[test]
fn selection_inside_an_export() {
    let source = "export function add(a,b)\nreturn a+b\nend\nexport local c=4\n";
    let range = Range::from_values(source.find("return"), source.find("\nend"));
    let actual = format_code(
        source,
        Config::default(),
        Some(range),
        OutputVerification::Full,
    )
    .unwrap();
    assert_eq!(
        actual,
        "export function add(a,b)\n\treturn a + b\nend\nexport local c=4\n"
    );
}

#[test]
fn invalid_exports_are_rejected() {
    for source in [
        "export local function f() end",
        "export local a = 1\nreturn a",
        "do export const x = 1 end",
        "export local x\nexport function x() end",
    ] {
        assert!(format_code(source, Config::default(), None, OutputVerification::Full).is_err());
    }
}

#[test]
fn daily_compatibility_module() {
    check(
        include_str!("fixtures/module-exports.luau"),
        &include_str!("fixtures/module-exports.expected.luau").replace("\r\n", "\n"),
    );
}

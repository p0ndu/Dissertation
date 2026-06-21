import pandas as pd
import re
import json
from sqlalchemy import text


def load_json(filepath):
    with open(filepath) as f:
        return json.load(f)


def test_connection(engine, table_name):
    with engine.connect() as conn:
        print(f"Testing connection to table {table_name}")
        res = pd.read_sql(f"select count(*) from {table_name}", conn)
        print(f"Table found, {res} entries")
        print()


def clone_table(engine, table_to_clone, name_of_clone):
    with engine.connect() as conn:
        # text() makes sqlalchemy treat it as raw sql
        conn.execute(text(f"CREATE TABLE {name_of_clone} LIKE {table_to_clone}"))
        conn.execute(
            text(f"INSERT INTO {name_of_clone} SELECT * FROM {table_to_clone}")
        )

        conn.commit()


def build_shadow_table(engine, table_to_clone, name_of_clone, dataset):
    with engine.connect() as conn:
        conn.execute(text(f"CREATE TABLE {name_of_clone} LIKE {table_to_clone}"))

    dataset.to_sql(name=name_of_clone, con=engine, if_exists="append", index=False)


def delete_table(engine, table_name):
    with engine.connect() as conn:
        conn.execute(text(f"DROP TABLE {table_name};"))


def test_cloning(engine, table_to_clone, table_name):
    clone_table(engine, table_to_clone, table_name)

    with engine.connect() as conn:
        print("Attemtping to clone table " + table_to_clone)
        count = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar()
        print(f"Table {table_name} created with {count} entries")

        print(f"Dropping table {table_name}")
        conn.execute(text(f"DROP TABLE {table_name}"))
        print("Table dropped")

        conn.commit()

        print("cloning test successful")


def get_single_fingerprint(engine, table_name, fingerprint_index=0):
    query = f"""
        SELECT *
        FROM {table_name}
        LIMIT 1 OFFSET {fingerprint_index}
    """
    with engine.connect() as conn:
        return pd.read_sql(text(query), conn)


def get_all_fingerprints(engine, table_name):
    query = f"SELECT * FROM {table_name}"
    with engine.connect() as conn:
        return pd.read_sql(text(query), conn)


#############################
# Parsing and Serialisation functions


def parse_plaintext(plaintext: str) -> list[str]:
    return [plaintext]


def serialise_plaintext(text: list[str]) -> str:
    return text[0]


def parse_pluginsJS(pluginsJS: str) -> list[str]:
    # strip spaces
    pluginsJS = pluginsJS.strip()

    # split string by the Plugin *: part
    # weird regex because the first plugin doesnt have a '. ' predceeding it but this works if i remove empty strings after

    # plugin_strings = re.split(r"(?:^|\. )Plugin \d+: ", pluginsJS)
    # just as a list comprehension to add null checking as a oneliner
    plugin_strings = [s for s in re.split(r"(?:^|\. )Plugin \d+: ", pluginsJS) if s]

    # safeguard for missing plugin data
    if not plugin_strings:
        return []

    # remove the trailing '.' on the final plugin
    # its good enough who cares
    final_string = plugin_strings[-1]
    final_string = final_string[:-1]  # this is kinda neat
    plugin_strings[-1] = final_string

    return plugin_strings


def serialise_pluginsJS(plugins: list[str]):
    # start with the leading space
    output_str = " "

    for plugin in range(len(plugins)):
        # add the "Plugin x: " part
        output_str += str("Plugin " + str(plugin) + ": ")

        # add the actual plugin part
        output_str += plugins[plugin]

        # add the ending
        output_str += ". "

    # remove the final trailing space, not in the DB for some reason
    output_str = output_str[:-1]

    return output_str


def parse_fontsFlash(plaintext: str) -> list[str]:
    fonts = plaintext.split("_")

    # safeguard for empty list, should happen but who knows
    if fonts == [""]:
        return []

    else:
        return fonts


def serialise_fontsFlash(fonts: list[str]) -> str:
    return "_".join(fonts)


# fpStalker wants it sorted
# I guess it doesnt care about the order of headers, just which ones arrive
# This may not get used, as none of this code should need to modify the headers sent, but i have it here incase
def parse_orderHttp(plaintext: str) -> str:
    parts = plaintext.split(" ")
    parts.sort()

    return " ".join(parts)


# serialise doesnt actually need to do anything
def serialise_orderHttp(orders: str) -> str:
    return orders


# default pair
DEFAULT_PARSE_SERIALISE = (parse_plaintext, serialise_plaintext)

# any attributes not mentioned here are handled using default parsers
PARSE_AND_SERIALISE_MAP = {
    "pluginsJS": (parse_pluginsJS, serialise_pluginsJS),
    "fontsFlash": (
        parse_fontsFlash,
        serialise_fontsFlash,
    ),
    # "orderHttp": (database_utils.parse_orderHttp, database_utils.serialise_orderHttp),
}


# lookup parse and serialise funcitons from map above
# if none is found it falls back to default, as that means the attribute should be plaintext
def lookup_parse_serialise(attr_name: str):
    return PARSE_AND_SERIALISE_MAP.get(attr_name, DEFAULT_PARSE_SERIALISE)


if __name__ == "__main__":
    # this just tests parse_pluginsJS
    plugin_string = " Plugin 0: ActiveTouch General Plugin Container; ActiveTouch General Plugin Container Version 105; npatgpc.dll. Plugin 1: Adobe Acrobat; Adobe PDF Plug-In For Firefox and Netscape 11.0.13; nppdf32.dll. Plugin 2: Adobe Acrobat; Adobe PDF Plug-In For Firefox and Netscape 11.0.13; nppdf32.dll. Plugin 3: Adobe Acrobat; Adobe PDF Plug-In For Firefox and Netscape 11.0.13; nppdf32.dll. Plugin 4: Google Update; Google Update; npGoogleUpdate3.dll. Plugin 5: Microsoft Office 2010; Office Authorization plug-in for NPAPI browsers; NPAUTHZ.DLL. Plugin 6: Microsoft Office 2010; The plug-in allows you to open and edit files using Microsoft Office applications; NPSPWRAP.DLL. Plugin 7: Microsoft Office 2013; The plugin allows you to have a better experience with Microsoft Lync; npMeetingJoinPluginOC.dll. Plugin 8: Microsoft Office 2013; The plugin allows you to have a better experience with Microsoft SharePoint; NPSPWRAP.DLL. Plugin 9: Shockwave Flash; Shockwave Flash 14.0 r0; NPSWF32_14_0_0_125.dll. Plugin 10: Silverlight Plug-In; 5.1.40728.0; npctrl.dll."

    for plugin in parse_pluginsJS(plugin_string):
        print(plugin)

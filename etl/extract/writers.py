import json
import os
from contextlib import contextmanager, suppress
from lxml import etree


@contextmanager
def atomic_write(file_path, mode="w", encoding="utf-8", newline=None, **kwargs):
    """
    Context manager that writes to a temporary file first, then atomically 
    replaces the target file if no exceptions occur.
    """
    temp_file_path = f"{file_path}.tmp"
    
    # Text mode options (encoding & newline are not valid in binary mode)
    open_kwargs = {"mode": mode, **kwargs}
    if "b" not in mode:
        open_kwargs["encoding"] = encoding
        open_kwargs["newline"] = newline

    try:
        with open(temp_file_path, **open_kwargs) as file:
            yield file
    except Exception:
        with suppress(FileNotFoundError):
            os.remove(temp_file_path)
        raise
    else:
        os.replace(temp_file_path, file_path)


def write_json(records, file_path):
    with atomic_write(file_path) as file:
        json.dump(records, file, ensure_ascii=False, indent=4)


def write_bytes(content, file_path):
    with atomic_write(file_path, mode="wb") as file:
        file.write(content)


def write_xml(elements, file_path, root_tag="records", pretty=True):
    """
    Wraps a list of lxml Elements in a root element and 
    atomically writes them to an XML file.
    """
    # 1. Create the container root element
    root = etree.Element(root_tag)

    # 2. Add all elements in the list to the root
    root.extend(elements)

    # 3. Wrap in an ElementTree
    tree = etree.ElementTree(root)

    # 4. Write atomically in binary mode ('wb')
    with atomic_write(file_path, mode="wb") as file:
        tree.write(
            file,
            encoding="utf-8",
            xml_declaration=True,
            pretty_print=pretty
        )

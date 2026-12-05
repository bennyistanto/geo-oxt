"""Shows a LibreOffice bug without using the extension: undo ends the program.

    "C:/Program Files/LibreOffice/program/python.exe" undo_crash.py

One undo step inserts a sheet and a shape, then names the shape, adds a named range, or both. Seen with 26.2.4.1.
"""
from office import office  # first, because it loads uno
from com.sun.star.awt import Size


def survives(name_shape, add_range):
    with office() as (ctx, desk):
        doc = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
        undo = doc.UndoManager
        undo.enterUndoContext("test")
        doc.Sheets.insertNewByName("New", 1)
        sheet = doc.Sheets.getByName("New")
        shape = doc.createInstance("com.sun.star.drawing.RectangleShape")
        sheet.DrawPage.add(shape)
        shape.setSize(Size(900, 900))
        if name_shape:
            shape.Name = "a shape"
        if add_range:
            cell = sheet.getCellByPosition(0, 0)
            doc.NamedRanges.addNewByName("Some_range", cell.AbsoluteName, cell.CellAddress, 0)
        undo.leaveUndoContext()
        try:
            undo.undo()
            return doc.Sheets.Count == 1
        except Exception:  # the connection is gone, because LibreOffice is
            return False


for case in ((True, False), (False, True), (True, True)):
    results = [survives(*case) for _ in range(3)]
    print(f"shape named: {case[0]!s:5}  range added: {case[1]!s:5}  undo worked in {sum(results)} of 3 runs", flush=True)

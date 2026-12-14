import sys
sys.path.append("src")
from citations import CitationManager

def test_toggle():
    cm = CitationManager(auto_insert=True)
    assert cm.auto_insert is True
    cm.toggle()
    assert cm.auto_insert is False
    print("toggle ok")

def test_add_and_render():
    cm = CitationManager(auto_insert=True)
    t = cm.add_citation("출처A", page=12)
    assert t == "[참고001]"
    bib = cm.render_bibliography()
    assert "[참고001]" in bib and "출처A" in bib
    print("add/render on ok")
    cm.toggle()
    bib2 = cm.render_bibliography()
    assert "- 출처A (p.12)" in bib2
    print("render off ok")

if __name__ == "__main__":
    test_toggle()
    test_add_and_render()

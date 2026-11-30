import pytest

from exemplia.socle.explications import html_reponse


@pytest.mark.parametrize(
    "texte",
    [
        "Bonjour <img src=x onerror=alert(1)>",
        "<script>alert(1)</script>",
        "a <b onmouseover=x()>b</b>",
        "![i](http://exemple.test/p.png?d=secret)",
        "[clic](javascript:alert(1))",
    ],
)
def test_texte_de_modele_inoffensif(texte):
    rendu = html_reponse(texte)
    for interdit in ("<img", "<script", "<b ", 'href="javascript:'):
        assert interdit not in rendu


def test_markdown_conserve():
    rendu = html_reponse("**gras**\n\n- un\n\n| a |\n|---|\n| 1 |")
    assert "<strong>gras</strong>" in rendu
    assert "<li>un</li>" in rendu
    assert "<table>" in rendu

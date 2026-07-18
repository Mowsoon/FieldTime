from src.domain.parsers.payload_parser import PayloadParser


def test_payload_parser_edges():
    assert PayloadParser.extract_project_and_pm(None) == ("", "")
    assert PayloadParser.extract_project_and_pm("") == ("", "")

    assert PayloadParser.extract_project_and_pm("P12345-FR") == ("P12345-FR", "")

    assert PayloadParser.extract_project_and_pm("PROJET-SANS-CODE\nJane Doe") == (
        "PROJET-SANS-CODE",
        "Jane Doe",
    )

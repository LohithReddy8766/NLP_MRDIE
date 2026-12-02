from unittest.mock import MagicMock, patch

from app.services.literature.europe_pmc_client import (
    EuropePMCClient,
    clean_xml_tags,
    parse_europe_pmc_result,
)


def test_clean_xml_tags():
    raw = "<b>Background:</b> Diabetic <i>cardiomyopathy</i> &amp; heart failure."
    cleaned = clean_xml_tags(raw)
    assert cleaned == "Background: Diabetic cardiomyopathy & heart failure."
    assert clean_xml_tags(None) == ""
    assert clean_xml_tags("") == ""


def test_parse_europe_pmc_result_complete():
    raw_item = {
        "id": "31000000",
        "source": "MED",
        "pmid": "31000000",
        "pmcid": "PMC7000000",
        "doi": "10.1016/j.jacc.2020.01.001",
        "title": "Cardiovascular risk in <i>type 2 diabetes</i>",
        "authorString": "Smith JA, Doe B, Johnson KL",
        "journalTitle": "Journal of the American College of Cardiology",
        "pubYear": "2020",
        "firstPublicationDate": "2020-03-15",
        "pubType": "research-article",
        "abstractText": "<p>A prospective cohort study of cardiovascular outcomes.</p>",
        "meshHeadingList": {
          "meshHeading": [
              {"descriptorName": "Diabetes Mellitus, Type 2"},
              {"descriptorName": "Cardiovascular Diseases"},
          ]
        },
        "keywordList": {
          "keyword": ["Biomarkers", "Heart Failure"]
        },
        "citedByCount": 42,
        "isOpenAccess": "Y",
    }

    parsed = parse_europe_pmc_result(raw_item)
    assert parsed["pmid"] == "31000000"
    assert parsed["doi"] == "10.1016/j.jacc.2020.01.001"
    assert parsed["title"] == "Cardiovascular risk in type 2 diabetes"
    assert "A prospective cohort study" in parsed["abstract"]
    assert parsed["authors"] == ["Smith JA", "Doe B", "Johnson KL"]
    assert parsed["journal"] == "Journal of the American College of Cardiology"
    assert parsed["publication_year"] == 2020
    assert parsed["publication_date"] == "2020-03-15"
    assert parsed["mesh_terms"] == ["Diabetes Mellitus, Type 2", "Cardiovascular Diseases"]
    assert parsed["keywords"] == ["Biomarkers", "Heart Failure"]
    assert parsed["citation_count"] == 42
    assert parsed["has_full_text"] is True
    assert parsed["source"] == "europe_pmc"
    assert "31000000" in parsed["url"]


def test_parse_europe_pmc_result_author_list():
    raw_item = {
        "id": "PMC8000000",
        "source": "PMC",
        "doi": "10.1038/s41586-021-00001",
        "title": "Novel Single-Cell Atlas",
        "authorList": {
            "author": [
                {"fullName": "Alice Wonderland"},
                {"firstName": "Bob", "lastName": "Builder"},
            ]
        },
        "pubYear": "2021",
        "journalInfo": {
            "journal": {"title": "Nature"}
        },
        "abstractText": "Single cell RNA sequencing.",
        "citedByCount": 10,
    }

    parsed = parse_europe_pmc_result(raw_item)
    assert parsed["pmid"] is None
    assert parsed["doi"] == "10.1038/s41586-021-00001"
    assert parsed["authors"] == ["Alice Wonderland", "Bob Builder"]
    assert parsed["journal"] == "Nature"
    assert parsed["publication_year"] == 2021
    assert parsed["citation_count"] == 10
    assert parsed["source"] == "europe_pmc"


def test_europe_pmc_client_search_articles():
    client = EuropePMCClient()
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "resultList": {
            "result": [
                {
                    "id": "12345",
                    "source": "MED",
                    "pmid": "12345",
                    "title": "Test Title",
                    "abstractText": "Test Abstract",
                }
            ]
        }
    }
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.Client") as mock_client_cls:
        mock_http = MagicMock()
        mock_http.get.return_value = mock_response
        mock_client_cls.return_value.__enter__.return_value = mock_http

        results = client.search_articles("diabetes", limit=5)
        assert len(results) == 1
        assert results[0]["pmid"] == "12345"
        assert results[0]["title"] == "Test Title"

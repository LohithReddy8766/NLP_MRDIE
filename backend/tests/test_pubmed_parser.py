from app.services.literature.pubmed_client import parse_pubmed_xml

SAMPLE_XML = """
<PubmedArticleSet>
  <PubmedArticle>
    <MedlineCitation>
      <PMID Version="1">12345</PMID>
      <Article>
        <ArticleTitle>Diabetes and cardiovascular risk</ArticleTitle>
        <Abstract>
          <AbstractText Label="BACKGROUND">Background text here.</AbstractText>
          <AbstractText Label="RESULTS">Results text here.</AbstractText>
        </Abstract>
        <AuthorList>
          <Author><ForeName>Jane</ForeName><LastName>Doe</LastName></Author>
        </AuthorList>
        <Journal><Title>Demo Journal</Title></Journal>
        <Journal><JournalIssue><PubDate><Year>2024</Year></PubDate></JournalIssue></Journal>
        <PublicationTypeList><PublicationType>Journal Article</PublicationType></PublicationTypeList>
      </Article>
      <MeshHeadingList><MeshHeading><DescriptorName>Diabetes Mellitus</DescriptorName></MeshHeading></MeshHeadingList>
    </MedlineCitation>
    <PubmedData><ArticleIdList><ArticleId IdType="doi">10.1000/test</ArticleId></ArticleIdList></PubmedData>
  </PubmedArticle>
</PubmedArticleSet>
"""


def test_parse_pubmed_xml():
    records = parse_pubmed_xml(SAMPLE_XML)
    assert len(records) == 1
    r = records[0]
    assert r["pmid"] == "12345"
    assert "Diabetes" in r["title"]
    assert "Background text" in r["abstract"]
    assert r["publication_year"] == 2024
    assert r["doi"] == "10.1000/test"

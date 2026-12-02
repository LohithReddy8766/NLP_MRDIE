from app.services.retrieval.search import reciprocal_rank_fusion


def test_rrf_orders_shared_items_higher():
    a = ["p1", "p2", "p3"]
    b = ["p2", "p1", "p4"]
    fused = reciprocal_rank_fusion([a, b], k=60)
    ids = [x[0] for x in fused]
    assert ids[0] in {"p1", "p2"}

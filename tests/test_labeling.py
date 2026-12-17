from ids.detector.labeling import Labeler


def test_id_inexistente_no_rompe():
    labeler = Labeler()
    ok, mensaje = labeler.evaluar_prediccion("no_existe", True)
    assert ok is False
    assert "no existe" in mensaje.lower()


def test_evaluar_dos_veces_el_mismo_id_falla_la_segunda():
    labeler = Labeler()
    labeler.register("abc123", "ATAQUE")
    ok1, _ = labeler.evaluar_prediccion("abc123", True)
    ok2, mensaje2 = labeler.evaluar_prediccion("abc123", False)
    assert ok1 is True
    assert ok2 is False
    assert "ya fue evaluado" in mensaje2.lower()


def test_metricas_con_un_acierto_y_un_error():
    labeler = Labeler()
    labeler.register("f1", "ATAQUE")
    labeler.register("f2", "NORMAL")
    labeler.evaluar_prediccion("f1", True)    # acierto (predijo ATAQUE, era ATAQUE)
    labeler.evaluar_prediccion("f2", True)    # error (predijo NORMAL, era ATAQUE)

    m = labeler.obtener_metricas()
    assert m["tp"] == 1
    assert m["fn"] == 1
    assert m["accuracy"] == 0.5
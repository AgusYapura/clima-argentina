from unittest.mock import MagicMock, patch

import pytest

from clima.ingestion.open_meteo import ErrorOpenMeteo, pedir_json


def respuesta(codigo, datos=None):
    r = MagicMock(status_code=codigo, text="detalle del error")
    r.json.return_value = datos
    return r


@patch("clima.ingestion.open_meteo.time.sleep")
@patch("clima.ingestion.open_meteo.requests.get")
def test_reintenta_429_y_termina_bien(get, sleep):
    get.side_effect = [respuesta(429), respuesta(429), respuesta(200, {"daily": {}})]
    assert pedir_json({}) == {"daily": {}}
    assert get.call_count == 3
    assert [c.args[0] for c in sleep.call_args_list] == [1, 2]  # espera creciente


@patch("clima.ingestion.open_meteo.time.sleep")
@patch("clima.ingestion.open_meteo.requests.get")
def test_avisa_claro_si_no_se_resuelve(get, sleep):
    get.return_value = respuesta(429)
    with pytest.raises(ErrorOpenMeteo, match="5 intentos"):
        pedir_json({})
    assert [c.args[0] for c in sleep.call_args_list] == [1, 2, 4, 8]


@patch("clima.ingestion.open_meteo.time.sleep")
@patch("clima.ingestion.open_meteo.requests.get")
def test_400_no_se_reintenta(get, sleep):
    get.return_value = respuesta(400)
    with pytest.raises(ErrorOpenMeteo, match="rechazó"):
        pedir_json({})
    assert get.call_count == 1
    sleep.assert_not_called()
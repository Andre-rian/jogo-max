"""A distribuição deve falhar fechada para áudio novo ou alterado após curadoria."""
import hashlib
import json
import pytest
from scripts.recursos_distribuicao import selecionar


@pytest.mark.parametrize('problema', ('sem_registro', 'bytes_alterados', 'licenca_generica'))
def test_empacotamento_recusa_audio_nao_aprovado(tmp_path, problema):
    sons = tmp_path / 'assets/sons'
    (sons / '_config').mkdir(parents=True)
    nome = 'teste.wav'
    dados = b'fixture de integridade; nao requer decodificacao'
    (sons / nome).write_bytes(dados)
    registro = {nome: {'licenca': 'CC0', 'sha256': hashlib.sha256(dados).hexdigest()}}
    if problema == 'sem_registro':
        registro.clear()
    elif problema == 'bytes_alterados':
        (sons / nome).write_bytes(b'outros bytes')
    else:
        registro[nome]['licenca'] = 'LIVRE'
    (sons / '_config/distribuicao.json').write_text(json.dumps(registro), encoding='utf-8')
    with pytest.raises(ValueError):
        selecionar(tmp_path)

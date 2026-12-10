"""Testes de robustez do painel.

Escritos depois de um NameError que derrubou o app publicado em 30/08/2026: o
bloco `except` do simulador financeiro usava CUSTO_REFERENCIA_HA, um nome que só
passa a existir se o `import` dentro do `try` tiver dado certo. Quando o import
falhou, o tratamento de erro quebrou junto e a tela inteira caiu.

Rode com:  python -m pytest software -q
"""
import ast
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
APP = RAIZ / "software" / "dashboard_web" / "app.py"
FINANCAS = RAIZ / "software" / "api_backend" / "financas.py"
REQUISITOS = RAIZ / "software" / "dashboard_web" / "requirements.txt"


def _nomes_ligados(corpo):
    """Nomes que só existem se o corpo do try rodar até o fim."""
    ligados = set()
    for no in corpo:
        for x in ast.walk(no):
            if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store):
                ligados.add(x.id)
            elif isinstance(x, (ast.Import, ast.ImportFrom)):
                for a in x.names:
                    ligados.add((a.asname or a.name).split(".")[0])
            elif isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                ligados.add(x.name)
    return ligados


def _nomes_lidos(corpo):
    lidos = set()
    for no in corpo:
        for x in ast.walk(no):
            if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load):
                lidos.add(x.id)
    return lidos


def test_tratamento_de_erro_nao_depende_do_try():
    """Nenhum `except` pode ler um nome que só o `try` cria."""
    problemas = []
    for arquivo in sorted((RAIZ / "software").rglob("*.py")):
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"), filename=str(arquivo))
        for no in ast.walk(arvore):
            if not isinstance(no, ast.Try):
                continue
            ligados = _nomes_ligados(no.body)
            for tratador in no.handlers:
                risco = sorted(ligados & _nomes_lidos(tratador.body))
                if risco:
                    rel = arquivo.relative_to(RAIZ)
                    problemas.append(f"{rel}:{tratador.lineno} usa {risco}")
    assert not problemas, "except depende de nome criado no try: " + "; ".join(problemas)


def _constante(arquivo: Path, nome: str) -> float:
    """Lê uma constante numérica de módulo sem importar o arquivo."""
    arvore = ast.parse(arquivo.read_text(encoding="utf-8"), filename=str(arquivo))
    for no in arvore.body:
        if isinstance(no, ast.Assign):
            for alvo in no.targets:
                if isinstance(alvo, ast.Name) and alvo.id == nome:
                    return float(ast.literal_eval(no.value))
    raise AssertionError(f"{nome} não encontrado em {arquivo.name}")


def test_levantamento_e_reservas_conferem_com_os_csv():
    """O produto inteiro tem que descrever um único levantamento da CONAB.

    Preço, custo, praça, data e a frase que situa o preço na série saem de
    pesquisa/dados/conab/levantamento_atual.json, gerado dos CSVs da extração.
    financas.py e app.py guardam uma cópia literal do mesmo levantamento, para
    subirem com números corretos se o arquivo não chegar ao deploy — e é aí que
    mora o risco: uma cópia defasada faz painel e API afirmarem preços
    diferentes sem ninguém perceber. Este teste roda a mesma conferência do CI.
    """
    sys.path.insert(0, str(RAIZ / "software" / "automacao_github"))
    import gera_levantamento_conab as gerador

    assert gerador.main(["--conferir"]) == 0, (
        "levantamento_atual.json ou as reservas de emergência estão defasados "
        "em relação aos CSVs da CONAB. Rode "
        "`python software/automacao_github/gera_levantamento_conab.py`.")


def test_preco_e_custo_saem_do_mesmo_levantamento():
    """A regra que a versão anterior quebrou ao exibir Chicago como porteira.

    O gerador tem que recusar um preço de um levantamento com o custo de outro,
    inclusive no caso real em que a CONAB publica custo sem divulgar preço — o
    0,00 da planilha não é cotação.
    """
    import csv

    sys.path.insert(0, str(RAIZ / "software" / "automacao_github"))
    import gera_levantamento_conab as gerador

    serie = gerador.ler_serie()
    com_preco = [l for l in serie if l["preco_recebido_saca"] > 0]
    adotado = com_preco[-1]

    lev = json.loads(gerador.SAIDA.read_text(encoding="utf-8"))
    assert lev["levantamento"] == adotado["levantamento"]
    assert lev["preco_recebido_saca"] == round(adotado["preco_recebido_saca"], 2)
    assert lev["custo_variavel_saca"] == round(adotado["custo_variavel_saca"], 2)
    assert lev["custo_fixo_saca"] == round(adotado["custo_fixo_saca"], 2)

    # E o custo por saca do levantamento adotado tem que ser o mesmo da
    # planilha por município, senão os dois CSVs vieram de extrações
    # diferentes.
    with (RAIZ / "pesquisa" / "dados" / "conab" /
          "custo_variavel_e_produtividade_por_municipio.csv").open(encoding="utf-8") as fh:
        por_municipio = {l["Municipio.Municipio"].strip('"').upper():
                         float(l["Custo Variavel Unid Comercializacao(R$)"])
                         for l in csv.DictReader(fh, delimiter=";")}
    assert por_municipio[lev["praca_csv"]] == lev["custo_variavel_saca"]


def test_reserva_vale_quando_o_levantamento_some():
    """A rede de segurança precisa funcionar, não só existir.

    Se o JSON não chegar ao deploy, API e painel têm que subir com os números
    do levantamento em vigor, e não quebrar nem servir zero — foi um NameError
    no caminho de erro que tirou o painel do ar em 30/08/2026.
    """
    sys.path.insert(0, str(RAIZ / "software" / "api_backend"))
    import financas

    original = financas.LEVANTAMENTO_JSON
    try:
        financas.LEVANTAMENTO_JSON = Path("/caminho/que/nao/existe.json")
        reserva = financas._carregar_levantamento()
    finally:
        financas.LEVANTAMENTO_JSON = original

    lev = json.loads((RAIZ / "pesquisa" / "dados" / "conab" /
                      "levantamento_atual.json").read_text(encoding="utf-8"))
    assert reserva["preco_recebido_saca"] == lev["preco_recebido_saca"]
    assert reserva["custo_operacional_ha"] == lev["custo_operacional_ha"]
    assert reserva["textos"]["descricao"] == lev["textos"]["descricao"]


def _funcoes_do_painel(nomes: tuple[str, ...], constantes: tuple[str, ...],
                      extras: dict) -> dict:
    """Extrai funções e constantes de app.py e as executa isoladas.

    O painel não pode ser importado num teste: o corpo do módulo é um script
    Streamlit que desenha a página inteira. As funções puras, porém, precisam
    ser exercitadas de verdade — não basta conferir que existem.

    As constantes vêm do PRÓPRIO app.py, e nunca são injetadas por `extras`.
    A primeira versão deste ajudante recebia os limiares de financas.py, e com
    isso o teste do espelho passava mesmo com os limiares do painel alterados —
    ou seja, não testava nada.
    """
    fonte = APP.read_text(encoding="utf-8")
    arvore = ast.parse(fonte, filename=str(APP))
    espaco = dict(extras)
    for nome in constantes:
        assert nome not in extras, (
            f"{nome} tem que vir de app.py, não ser injetada pelo teste")
    for no in arvore.body:
        if isinstance(no, ast.Assign) and any(
                isinstance(a, ast.Name) and a.id in constantes for a in no.targets):
            exec(compile(ast.Module([no], []), str(APP), "exec"), espaco)
        elif isinstance(no, ast.FunctionDef) and no.name in nomes:
            exec(compile(ast.Module([no], []), str(APP), "exec"), espaco)
    faltando = [n for n in nomes + constantes if n not in espaco]
    assert not faltando, f"não encontrei em app.py: {faltando}"
    return espaco


def test_produto_denuncia_levantamento_velho():
    """A pergunta é: aberto daqui a dois anos, o produto exibe o preço de 2026
    como se fosse o de hoje?

    Não pode. O levantamento é um arquivo estático e a automação depende de
    alguém manter o repositório; o usuário do aplicativo não vê issue nenhuma.
    A idade tem que ser calculada na leitura, nunca gravada, para o produto se
    denunciar sozinho sem rede e sem manutenção.
    """
    from datetime import date

    sys.path.insert(0, str(RAIZ / "software" / "api_backend"))
    import financas

    lev = json.loads((RAIZ / "pesquisa" / "dados" / "conab" /
                      "levantamento_atual.json").read_text(encoding="utf-8"))
    sigla, _, ano = lev["levantamento"].partition("-")
    mes = financas.MESES_SIGLA[sigla.upper()]
    publicado = date(int(ano), mes, 1)

    def somar_meses(base, n):
        total = base.month - 1 + n
        return date(base.year + total // 12, total % 12 + 1, 1)

    # Dentro da cadência usual da CONAB, silêncio.
    assert financas.aviso_de_defasagem(somar_meses(publicado, 2)) is None
    assert financas.aviso_de_defasagem(somar_meses(publicado, 4)) is None
    # Passada a cadência, o produto relata a idade e manda conferir. Não
    # afirma que exista levantamento mais novo: quem sabe isso é o portal, e
    # nem o painel nem a API o alcançam.
    aviso = financas.aviso_de_defasagem(somar_meses(publicado, 6))
    assert aviso and "confira no portal" in aviso
    assert "provavelmente" not in aviso
    # Dois anos depois, o alerta muda de tom e manda editar o campo.
    dois_anos = financas.aviso_de_defasagem(somar_meses(publicado, 24))
    assert dois_anos and "referência histórica" in dois_anos
    assert "mais de 2 anos" in dois_anos


def test_painel_e_api_avisam_com_as_mesmas_palavras():
    """O painel espelha a função de financas.py porque não pode depender de
    importá-lo. Espelho que diverge é pior que espelho nenhum: as duas telas do
    mesmo produto passariam a descrever o preço de formas diferentes."""
    from datetime import date

    sys.path.insert(0, str(RAIZ / "software" / "api_backend"))
    import financas

    painel = _funcoes_do_painel(
        nomes=("meses_desde_o_levantamento", "aviso_de_defasagem"),
        constantes=("MESES_SIGLA_CONAB", "MESES_PARA_AVISAR_CONAB",
                    "MESES_PARA_ALERTAR_CONAB"),
        extras={"LEVANTAMENTO_CONAB": financas.LEVANTAMENTO, "date": date})

    for quando in (date(2026, 3, 1), date(2026, 7, 1), date(2026, 9, 4),
                   date(2027, 3, 1), date(2028, 9, 4), date(2031, 1, 1)):
        assert painel["meses_desde_o_levantamento"](quando) == \
            financas.meses_desde_o_levantamento(quando), quando
        assert painel["aviso_de_defasagem"](quando) == \
            financas.aviso_de_defasagem(quando), quando


def test_requisitos_declaram_o_que_financas_importa():
    """O painel importa financas.py; o que financas.py usa precisa estar no
    requirements.txt do painel, e não só como dependência transitiva."""
    declarados = {
        linha.split("=")[0].split(">")[0].split("<")[0].split("[")[0].strip().lower()
        for linha in REQUISITOS.read_text(encoding="utf-8").splitlines()
        if linha.strip() and not linha.lstrip().startswith("#")
    }
    arvore = ast.parse(FINANCAS.read_text(encoding="utf-8"), filename=str(FINANCAS))
    faltando = []
    for no in arvore.body:
        if isinstance(no, ast.Import):
            modulos = [a.name.split(".")[0] for a in no.names]
        elif isinstance(no, ast.ImportFrom) and no.level == 0 and no.module:
            modulos = [no.module.split(".")[0]]
        else:
            continue
        for m in modulos:
            # Módulo vizinho no mesmo diretório não é dependência a declarar:
            # viaja junto com o próprio arquivo.
            local = (FINANCAS.parent / f"{m}.py").exists()
            if (m not in sys.stdlib_module_names and not local
                    and m.lower() not in declarados):
                faltando.append(m)
    assert not faltando, f"ausentes em dashboard_web/requirements.txt: {faltando}"


def test_referencia_da_conab_na_legenda_do_preco():
    """A média do mês da CONAB no estado entra na legenda do preço com o mês à
    vista; sem a coleta (ou com o dado estragado), a legenda fica como era."""
    painel = _funcoes_do_painel(nomes=("referencia_conab_md", "brl_md", "brl"), constantes=(), extras={})
    frase = painel["referencia_conab_md"]
    assert frase({"uf": "PA", "mes": "2026-10", "preco_saca": 133.8}, "no Pará") == (
        " **Referência oficial:** CONAB, preço recebido pelo produtor no Pará, "
        "média de 10/2026: R\\$ 133,80/sc.")
    assert "em Mato Grosso" in frase({"uf": "MT", "mes": "2026-10", "preco_saca": 137.4}, "em Mato Grosso")
    assert frase(None, "no Pará") == ""
    assert frase({"mes": "outubro", "preco_saca": 133.8}, "no Pará") == ""
    assert frase({"mes": "2026-10", "preco_saca": None}, "no Pará") == ""


def test_referencia_regional_da_conab_mostra_a_variacao_na_semana():
    """Cada região sai com a data e, quando há semana anterior, a variação."""
    from datetime import datetime
    painel = _funcoes_do_painel(nomes=("referencia_conab_regional_md", "variacao_semanal_md", "brl_md", "brl"),
                                constantes=(), extras={"datetime": datetime})
    frase = painel["referencia_conab_regional_md"]
    regioes = [
        {"regiao_imediata": "Paragominas", "preco_saca": 156.0, "fim": "2026-12-04", "variacao_saca": 10.2},
        {"regiao_imediata": "Redenção", "preco_saca": 115.8, "fim": "2026-12-04", "variacao_saca": -6.0},
        {"regiao_imediata": "Santarém", "preco_saca": 136.2, "fim": "2026-12-04", "variacao_saca": 0.0},
        {"regiao_imediata": "Altamira", "preco_saca": 130.0, "fim": "2026-12-04", "variacao_saca": None},
        {"regiao_imediata": "Marabá", "preco_saca": 132.0, "fim": "2026-12-04"},
    ]
    texto = frase(regioes)
    assert "Paragominas R\\$ 156,00/sc (04/12/2026, ▲ R\\$ 10,20 na semana)" in texto
    assert "Redenção R\\$ 115,80/sc (04/12/2026, ▼ R\\$ 6,00 na semana)" in texto
    assert "Santarém R\\$ 136,20/sc (04/12/2026, estável na semana)" in texto
    # Sem semana anterior (ou API antiga, sem o campo), fica só a data.
    assert "Altamira R\\$ 130,00/sc (04/12/2026)" in texto
    assert "Marabá R\\$ 132,00/sc (04/12/2026)" in texto
    assert frase([]) == ""


def test_sobre_do_painel_segue_a_portaria_em_uso(tmp_path):
    """O "Sobre" citava a Portaria SDA/MAPA nº 1.579/2026 e a safra 2026/2027
    por extenso, e a descrição da rota da API, a mesma portaria.

    A coleta troca de portaria e de tábua do ZARC sozinha. Um texto escrito à
    mão passaria a citar a portaria vencida sem que nada falhasse. O do painel
    tem que sair do arquivo que a coleta grava, e o painel tem que abrir sem
    esse arquivo.
    """
    import re

    painel = _funcoes_do_painel(
        nomes=("fontes_do_plantio_md",), constantes=("DADOS", "FONTES_PLANTIO_JSON"),
        extras={"json": json, "Path": Path, "__file__": str(APP)})
    texto = painel["fontes_do_plantio_md"]

    # Com o arquivo da coleta, a portaria, o endereço e a safra são os dele.
    real = json.loads((RAIZ / "pesquisa" / "dados" / "plantio" /
                       "fontes_plantio.json").read_text(encoding="utf-8"))
    hoje = texto()
    assert f"da [{real['calendario']['fonte']}]({real['calendario']['url']})" in hoje
    assert f"na safra {real['safra']}" in hoje and "toda semana" in hoje
    # Uma linha só: o texto entra no meio de uma lista em Markdown.
    assert "\n" not in hoje

    # Na virada da safra, entra a portaria nova, e o texto diz que a tábua do
    # ZARC ainda é a da safra anterior.
    virada = tmp_path / "fontes_plantio.json"
    virada.write_text(json.dumps({
        "safra": "2027/2028",
        "calendario": {"fonte": "Portaria SDA/MAPA nº 2.001, de 6 de abril de 2027",
                       "url": "https://dou/2001"},
        "zarc": {"safra": "2026/2027"}}), encoding="utf-8")
    depois = texto(virada)
    assert "da [Portaria SDA/MAPA nº 2.001, de 6 de abril de 2027](https://dou/2001)" in depois
    assert "na safra 2027/2028" in depois
    assert "da safra 2026/2027 (a da safra 2027/2028 ainda não saiu)" in depois
    assert "da mesma safra" in hoje and "da mesma safra" not in depois

    # Sem o arquivo, ou com ele estragado, o painel abre e não cita portaria
    # nem safra nenhuma.
    estragado = tmp_path / "estragado.json"
    estragado.write_text('{"safra": "2027/2028"', encoding="utf-8")
    sem_calendario = tmp_path / "sem_calendario.json"
    sem_calendario.write_text('{"safra": "2027/2028"}', encoding="utf-8")
    for ruim in (tmp_path / "nao_existe.json", estragado, sem_calendario):
        generico = texto(ruim)
        assert "da portaria da SDA/MAPA em vigor" in generico and "toda semana" in generico
        assert not re.search(r"\d", generico), generico

    # E o texto fixo não volta: nem o painel nem a API escrevem a portaria ou
    # a safra à mão.
    for arquivo in (APP, RAIZ / "software" / "api_backend" / "api.py"):
        fonte = arquivo.read_text(encoding="utf-8")
        fixos = re.findall(r"Portaria SDA/MAPA nº\s*\d[\d.]*|safra 20\d\d/20\d\d", fonte)
        assert not fixos, (f"{arquivo.name} escreve {fixos} à mão; a portaria e a safra em uso "
                           "saem de pesquisa/dados/plantio/fontes_plantio.json")


def test_sinal_do_resultado_avisa_quando_depende_do_rateio():
    """Sem o custo aberto por item, os dois rateios possíveis do custo variável
    discordam sobre lucro ou prejuízo acima da produtividade de referência, e o
    painel mostra os dois em vez de pintar um de verde."""
    import json as _json

    lev = _json.loads((RAIZ / "pesquisa" / "dados" / "conab" /
                       "levantamento_atual.json").read_text(encoding="utf-8"))
    lev.pop("custo_por_componente", None)   # levantamento sem os itens
    painel = _funcoes_do_painel(
        nomes=("resultado_por_hectare",),
        constantes=(),
        extras={"LEVANTAMENTO_CONAB": lev})
    calcular = painel["resultado_por_hectare"]
    preco = lev["preco_recebido_saca"]
    prod_ref = lev["produtividade_referencia_sc_ha"]

    # Na produtividade de referência os dois rateios coincidem, por construção.
    valor, outro, incerto = calcular(prod_ref, preco)
    assert outro is not None
    assert abs(valor - outro) < 0.01
    assert not incerto

    # Acima dela, com margem estreita, o sinal se inverte.
    valor, outro, incerto = calcular(52.0, preco)
    assert incerto, "a 52 sc/ha os dois rateios discordam e o teste tem que ver isso"
    assert valor > 0 > outro

    # Com custo informado pelo produtor não há rateio a discutir.
    valor, outro, incerto = calcular(52.0, preco, 4000.0)
    assert outro is None and not incerto
    assert abs(valor - (52.0 * preco - 4000.0)) < 0.01


def test_com_o_custo_aberto_por_item_o_resultado_tem_um_valor_so():
    """O levantamento em uso traz o custo por item: área, transporte e CESSR.
    Na referência ele devolve o resultado da CONAB; acima dela, um valor só."""
    import json as _json

    lev = _json.loads((RAIZ / "pesquisa" / "dados" / "conab" /
                       "levantamento_atual.json").read_text(encoding="utf-8"))
    comp = lev["custo_por_componente"]
    painel = _funcoes_do_painel(
        nomes=("resultado_por_hectare",),
        constantes=(),
        extras={"LEVANTAMENTO_CONAB": lev})
    calcular = painel["resultado_por_hectare"]
    preco = lev["preco_recebido_saca"]
    prod_ref = lev["produtividade_referencia_sc_ha"]

    valor, outro, incerto = calcular(prod_ref, preco)
    assert outro is None and not incerto
    assert abs(valor - (prod_ref * preco - lev["custo_operacional_ha"])) < 1.0

    valor, outro, incerto = calcular(52.0, preco)
    esperado = 52.0 * preco - (comp["area_ha"] + (comp["transporte_saca"] + comp["taxa_receita"] * preco) * 52.0)
    assert outro is None and not incerto
    assert abs(valor - esperado) < 0.01


def _atribuicao(modulo: ast.Module, nome: str):
    """Valor de uma atribuição de módulo, lido sem importar o arquivo."""
    for no in modulo.body:
        if isinstance(no, ast.Assign) and any(
                isinstance(a, ast.Name) and a.id == nome for a in no.targets):
            return ast.literal_eval(no.value)
    raise AssertionError(f"{nome} não está declarado em model.py")


def test_app_recarrega_a_versao_atual_do_modelo():
    """O Streamlit Cloud não pode manter em memória um model.py anterior."""
    modulo = ast.parse((RAIZ / "software" / "dashboard_web" / "model.py")
                       .read_text(encoding="utf-8"))
    versao = _atribuicao(modulo, "VERSAO_DO_MODULO")
    codigo_app = APP.read_text(encoding="utf-8")
    guarda = f'if getattr(M, "VERSAO_DO_MODULO", 0) < {versao}:'
    assert guarda in codigo_app, (
        f"app.py precisa recarregar model.py quando a versão for menor que {versao}.")

def test_metricas_publicadas_pertencem_ao_modelo_que_o_painel_roda():
    """Reprova se as métricas do topo forem de outro modelo.

    Entre 26/07/2026 e 18/09/2026 foi o que aconteceu: o commit e5e3d8e trocou
    o MLPRegressor por uma RandomForestRegressor para dar resposta aos cursores
    de clima, e metricas_validacao.json nunca foi regerado. Os quatro
    indicadores do topo — erro típico, erro relativo, R² do modelo e R² da
    referência — continuaram sendo os do modelo anterior, e o painel passou a
    prever com um modelo e a informar a precisão de outro.

    Refazer a validação aqui levaria dezenas de segundos. Em vez disso o
    arquivo guarda a identidade de quem o produziu, e o teste a compara com o
    que model.py declara — lendo o arquivo, sem importá-lo, porque este job
    instala só pytest, pandas e requests, e o sklearn não está entre eles.
    """
    modulo = ast.parse((RAIZ / "software" / "dashboard_web" / "model.py")
                       .read_text(encoding="utf-8"))
    declarado = {
        "classe": _atribuicao(modulo, "REGRESSOR"),
        "parametros": {k: str(v) for k, v
                       in sorted(_atribuicao(modulo, "HIPERPARAMETROS").items())},
    }
    metricas = json.loads(
        (RAIZ / "pesquisa" / "dados" / "metricas_validacao.json")
        .read_text(encoding="utf-8"))
    gravado = metricas.get("modelo")
    assert gravado, (
        "metricas_validacao.json não diz que modelo o produziu. Rode "
        "software/automacao_github/gera_metricas.py para regravá-lo.")
    assert gravado == declarado, (
        f"as métricas publicadas são de {gravado}, mas o painel roda "
        f"{declarado}. Regere as métricas ou volte o modelo.")

def test_anyio_usa_versao_com_correcoes_de_seguranca():
    """Impede reintroduzir as três vulnerabilidades corrigidas no AnyIO 4.14.2."""
    linhas = [
        linha.strip() for linha in REQUISITOS.read_text(encoding="utf-8").splitlines()
        if linha.strip() and not linha.lstrip().startswith("#")
    ]
    pins = [linha for linha in linhas if linha.lower().startswith("anyio")]
    assert pins == ["anyio==4.14.2"], (
        "O painel deve fixar AnyIO 4.14.2, versão que corrige os alertas "
        "de TLS/IDNA, extra_groups e process-pool."
    )

def test_aviso_conab_usa_levantamento_do_estado_selecionado():
    from datetime import date
    painel = _funcoes_do_painel(
        nomes=("meses_desde_o_levantamento", "aviso_de_defasagem"),
        constantes=("MESES_SIGLA_CONAB", "MESES_PARA_AVISAR_CONAB",
                    "MESES_PARA_ALERTAR_CONAB"),
        extras={"date": date, "LEVANTAMENTO_CONAB": {
            "levantamento": "MAR-2026",
            "levantamento_extenso": "março de 2026"}})
    outro = {"levantamento": "OUT-2026", "levantamento_extenso": "outubro de 2026"}
    hoje = date(2027, 4, 1)
    assert painel["meses_desde_o_levantamento"](hoje, outro) == 6
    aviso = painel["aviso_de_defasagem"](hoje, outro)
    assert aviso and "outubro de 2026" in aviso and "6 meses" in aviso
    assert "março de 2026" not in aviso


def test_texto_economico_do_sobre_respeita_a_praca_e_o_estado():
    painel = _funcoes_do_painel(
        nomes=("texto_conab_sobre",), constantes=(),
        extras={"brl_md": lambda v, d=0: f"R$ {v:.{d}f}",
                "esc_md": lambda s: s})
    lev = {
        "praca": "Sorriso (MT)", "levantamento_extenso": "março de 2026",
        "preco_recebido_saca": 103.90,
        "textos": {"nota_preco": "nota de preço", "nota_custo": "nota de custo"}
    }
    preco, custo = painel["texto_conab_sobre"](lev, "RO", "Rondônia")
    assert "Rondônia" in preco and "Sorriso (MT)" in preco
    assert "não uma cotação local" in preco
    assert "fallback" in preco
    assert "não oferece praça de custo em Rondônia" in custo
    preco_mt, custo_mt = painel["texto_conab_sobre"](lev, "MT", "Mato Grosso")
    assert "referência de Mato Grosso" in preco_mt
    assert "quando não há cotação diária válida" in preco_mt
    assert "em Mato Grosso" in custo_mt
    assert "Pará" not in preco_mt + custo_mt


def test_custo_antigo_e_avisado_mesmo_com_preco_diario():
    from datetime import date
    painel = _funcoes_do_painel(
        nomes=("meses_desde_o_levantamento", "aviso_custo_defasado"),
        constantes=("MESES_SIGLA_CONAB", "MESES_PARA_AVISAR_CONAB",
                    "MESES_PARA_ALERTAR_CONAB"),
        extras={"date": date, "LEVANTAMENTO_CONAB": {
            "levantamento": "MAR-2026",
            "levantamento_extenso": "março de 2026"}})
    lev = {"levantamento": "OUT-2026", "levantamento_extenso": "outubro de 2026"}
    aviso = painel["aviso_custo_defasado"](date(2027, 4, 1), lev)
    assert aviso and "custo continua vindo" in aviso
    assert "outubro de 2026" in aviso and "6 meses" in aviso
    assert "preço" not in aviso.lower()


def test_cache_do_modelo_muda_quando_a_base_muda(tmp_path):
    """O modelo em cache precisa ser reconstruído quando o CSV muda.

    O Streamlit cache_resource usa os argumentos da função como chave. Passar
    só o caminho do CSV mantém a mesma chave mesmo depois de um novo commit de
    dados; a assinatura SHA-256 do conteúdo torna a invalidação determinística.
    """
    import hashlib

    arvore = ast.parse(APP.read_text(encoding="utf-8"), filename=str(APP))
    funcao = next((n for n in arvore.body
                   if isinstance(n, ast.FunctionDef) and n.name == "_assinatura_arquivos"), None)
    assert funcao is not None, "app.py precisa calcular a assinatura dos arquivos de dados"
    espaco = {"hashlib": hashlib, "Path": Path}
    exec(compile(ast.Module(body=[funcao], type_ignores=[]), str(APP), "exec"), espaco)

    base = tmp_path / "soja.csv"
    metricas = tmp_path / "metricas.json"
    base.write_text("municipio,ano\\nA,2025\\n", encoding="utf-8")
    metricas.write_text('{"rmse": 10}', encoding="utf-8")
    antes = espaco["_assinatura_arquivos"](base, metricas)
    base.write_text("municipio,ano\\nA,2026\\n", encoding="utf-8")
    depois = espaco["_assinatura_arquivos"](base, metricas)
    assert antes != depois

    preparar = next((n for n in arvore.body
                     if isinstance(n, ast.FunctionDef) and n.name == "preparar"), None)
    assert preparar is not None
    assert "assinatura_dados" in {a.arg for a in preparar.args.args}
    chamada = next((n for n in ast.walk(arvore)
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                    and n.func.id == "preparar"), None)
    assert chamada is not None
    assert any(k.arg == "assinatura_dados" for k in chamada.keywords)


def test_pwa_atualiza_abas_abertas_apos_novo_deploy():
    """O painel instalado não deve ficar preso ao JavaScript de uma versão antiga."""
    sw = (RAIZ / "software" / "dashboard_frontend" / "public" / "sw.js").read_text(
        encoding="utf-8")
    entrada = (RAIZ / "software" / "dashboard_frontend" / "src" / "main.tsx").read_text(
        encoding="utf-8")
    assert 'const CACHE = "agrointeligencia-shell-v3";' in sw
    assert "controllerchange" in entrada
    assert "updateViaCache" in entrada
    assert "registro.update()" in entrada

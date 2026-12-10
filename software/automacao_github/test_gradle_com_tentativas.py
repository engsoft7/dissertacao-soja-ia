# -*- coding: utf-8 -*-
"""Repetição do Gradle quando o download de uma dependência falha.

O job das imagens da loja caiu em 08/12/2026 com um 429 do Maven Central. O
script gradle_com_tentativas.sh repete só falhas de rede; erro de compilação
ou de teste reprova na primeira vez. Os testes usam um gradlew falso que conta
as chamadas e falha nas primeiras com a mensagem pedida.
"""
import os
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "gradle_com_tentativas.sh"

MSG_429 = (
    "> Could not GET 'https://repo.maven.apache.org/maven2/org/robolectric/nativeruntime-dist-compat/1.0.20/"
    "nativeruntime-dist-compat-1.0.20.jar'.\n"
    "   > Received status code 429 from server: Too Many Requests"
)
MSG_TESTE = "> Task :app:testDebugUnitTest FAILED\n3 tests completed, 1 failed"


def _gradlew_falso(pasta: Path, falhas: int, mensagem: str) -> Path:
    contador = pasta / "chamadas"
    contador.write_text("0")
    gradlew = pasta / "gradlew"
    gradlew.write_text(
        "#!/usr/bin/env bash\n"
        f"n=$(( $(cat '{contador}') + 1 ))\n"
        f"echo $n > '{contador}'\n"
        f"if [ $n -le {falhas} ]; then\n"
        f"  cat <<'FIM'\n{mensagem}\nFIM\n"
        "  exit 1\n"
        "fi\n"
        "echo BUILD SUCCESSFUL\n"
    )
    gradlew.chmod(0o755)
    return gradlew


def _roda(tmp_path: Path, falhas: int, mensagem: str = MSG_429):
    gradlew = _gradlew_falso(tmp_path, falhas, mensagem)
    env = dict(os.environ, GRADLEW=str(gradlew), GRADLE_ESPERA="0", GRADLE_TENTATIVAS="3")
    r = subprocess.run(["bash", str(SCRIPT), "--no-daemon", "assembleDebug"],
                       capture_output=True, text=True, env=env, cwd=tmp_path)
    chamadas = int((tmp_path / "chamadas").read_text())
    return r, chamadas


def test_passa_na_primeira(tmp_path):
    r, chamadas = _roda(tmp_path, falhas=0)
    assert r.returncode == 0
    assert chamadas == 1


def test_repete_depois_do_429_do_maven(tmp_path):
    r, chamadas = _roda(tmp_path, falhas=1)
    assert r.returncode == 0
    assert chamadas == 2
    assert "Nova tentativa" in r.stdout


def test_desiste_depois_de_tres_falhas_de_rede(tmp_path):
    r, chamadas = _roda(tmp_path, falhas=5)
    assert r.returncode != 0
    assert chamadas == 3
    assert "::error::" in r.stdout


def test_falha_de_teste_nao_repete(tmp_path):
    r, chamadas = _roda(tmp_path, falhas=1, mensagem=MSG_TESTE)
    assert r.returncode != 0
    assert chamadas == 1


def test_erro_5xx_tambem_repete(tmp_path):
    r, chamadas = _roda(tmp_path, falhas=2, mensagem="> Received status code 503 from server: Service Unavailable")
    assert r.returncode == 0
    assert chamadas == 3


def test_repassa_os_argumentos(tmp_path):
    gradlew = tmp_path / "gradlew"
    gradlew.write_text('#!/usr/bin/env bash\necho "args: $*" > "$(dirname "$0")/args"\n')
    gradlew.chmod(0o755)
    env = dict(os.environ, GRADLEW=str(gradlew), GRADLE_ESPERA="0")
    tarefa = "com.agrointeligencia.app.CapturasDeTelaTest.loja*"
    r = subprocess.run(["bash", str(SCRIPT), "--no-daemon", "testDebugUnitTest", "--tests", tarefa],
                       capture_output=True, text=True, env=env, cwd=tmp_path)
    assert r.returncode == 0
    assert (tmp_path / "args").read_text().strip() == f"args: --no-daemon testDebugUnitTest --tests {tarefa}"

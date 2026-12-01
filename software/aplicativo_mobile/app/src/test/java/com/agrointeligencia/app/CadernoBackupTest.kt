package com.agrointeligencia.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class CadernoBackupTest {
    private val amostra = listOf(
        RegistroCaderno(101L, 2027, TipoRegistro.PLANTIO, "2026-11-20", "Cultivar A", area = 12.5),
        RegistroCaderno(102L, 2027, TipoRegistro.VENDA, "2027-05-10", "Cooperativa", quantidade = 30.0, valor = 135.5)
    )

    private fun jsonLancamento(lancamento: String) =
        """{"aplicativo":"AgroInteligencia","versao_esquema":1,"exportado_em":"2026-12-01T00:00:00Z","lancamentos":[$lancamento]}"""

    @Test fun exportaEImportaSemPerderCampos() {
        val restaurado = restauraBackupCaderno(backupCaderno(amostra))
        assertEquals(amostra, restaurado)
    }

    @Test fun rejeitaVersaoDeEsquemaDesconhecida() {
        val json = backupCaderno(amostra).replace("\"versao_esquema\":1", "\"versao_esquema\":99")
        assertThrows(IllegalArgumentException::class.java) { restauraBackupCaderno(json) }
    }

    @Test fun rejeitaIdDuplicado() {
        val json = backupCaderno(amostra).replace("\"id\":102", "\"id\":101")
        assertThrows(IllegalArgumentException::class.java) { restauraBackupCaderno(json) }
    }

    @Test fun rejeitaArquivoIncompativel() {
        assertThrows(IllegalArgumentException::class.java) { restauraBackupCaderno("{\"aplicativo\":\"outro\"}") }
    }

    @Test fun rejeitaBackupAcimaDoLimite() {
        assertThrows(IllegalArgumentException::class.java) { restauraBackupCaderno(" ".repeat(5 * 1024 * 1024 + 1)) }
    }

    @Test fun rejeitaTipoObrigatorioAusenteSemDerrubarAplicativo() {
        val json = jsonLancamento("""{"id":1,"safra":2027,"data":"2026-11-20","descricao":"Plantio"}""")
        assertThrows(IllegalArgumentException::class.java) { restauraBackupCaderno(json) }
    }

    @Test fun rejeitaDescricaoComTipoIncorreto() {
        val json = jsonLancamento("""{"id":1,"safra":2027,"tipo":"PLANTIO","data":"2026-11-20","descricao":42}""")
        assertThrows(IllegalArgumentException::class.java) { restauraBackupCaderno(json) }
    }

    @Test fun rejeitaValorNumericoComoTexto() {
        val json = jsonLancamento("""{"id":1,"safra":2027,"tipo":"PLANTIO","data":"2026-11-20","area":"12,5"}""")
        assertThrows(IllegalArgumentException::class.java) { restauraBackupCaderno(json) }
    }

    @Test fun rejeitaTipoDesconhecido() {
        val json = jsonLancamento("""{"id":1,"safra":2027,"tipo":"COLHEITA_FUTURA","data":"2026-11-20","descricao":""}""")
        assertThrows(IllegalArgumentException::class.java) { restauraBackupCaderno(json) }
    }

    @Test fun rejeitaDescricaoObrigatoriaAusente() {
        val json = jsonLancamento("""{"id":1,"safra":2027,"tipo":"PLANTIO","data":"2026-11-20"}""")
        assertThrows(IllegalArgumentException::class.java) { restauraBackupCaderno(json) }
    }
}

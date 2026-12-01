package com.agrointeligencia.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class CadernoBackupTest {
    private val amostra = listOf(
        RegistroCaderno(101L, 2027, TipoRegistro.PLANTIO, "2026-11-20", "Cultivar A", area = 12.5),
        RegistroCaderno(102L, 2027, TipoRegistro.VENDA, "2027-05-10", "Cooperativa", quantidade = 30.0, valor = 135.5)
    )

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
}

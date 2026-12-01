package com.agrointeligencia.app

import android.app.Application
import java.io.File
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35]) // Usa Android 15, suportado pelo Robolectric; compileSdk 37 não é runtime de teste.
class CadernoArmazenamentoTest {
    private val context: Application
        get() = RuntimeEnvironment.getApplication()

    @Test fun gravaELeCaderno() {
        val arquivo = File(context.filesDir, "caderno_safra.json")
        arquivo.delete()
        val registros = listOf(
            RegistroCaderno(1L, 2027, TipoRegistro.PLANTIO, "2026-11-20", "Talhão A", area = 8.5)
        )

        gravaCaderno(context, registros)

        assertEquals(registros, leCaderno(context))
        arquivo.delete()
        File(context.filesDir, "caderno_safra.json.tmp").delete()
    }

    @Test fun substituiArquivoExistenteSemPerderOsNovosLancamentos() {
        val arquivo = File(context.filesDir, "caderno_safra.json")
        arquivo.delete()
        val antigos = listOf(
            RegistroCaderno(1L, 2027, TipoRegistro.PLANTIO, "2026-11-20", "Talhão antigo", area = 4.0)
        )
        val novos = listOf(
            RegistroCaderno(2L, 2027, TipoRegistro.COLHEITA, "2027-05-20", "Talhão novo", area = 6.0, quantidade = 180.0)
        )
        gravaCaderno(context, antigos)
        gravaCaderno(context, novos)

        assertEquals(novos, leCaderno(context))
        arquivo.delete()
        File(context.filesDir, "caderno_safra.json.tmp").delete()
    }
}

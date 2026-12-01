package com.agrointeligencia.app

import com.google.gson.Gson
import com.google.gson.JsonParseException
import com.google.gson.JsonParser
import java.time.LocalDate
import java.time.Instant

private const val VERSAO_BACKUP_CADERNO = 1
private const val MAX_LANCAMENTOS_BACKUP = 100_000

private data class BackupCaderno(
    val aplicativo: String,
    val versao_esquema: Int,
    val exportado_em: String,
    val lancamentos: List<RegistroCaderno>
)

/** Serializa somente os dados do Caderno; não inclui localização, fotos nem dados de conta. */
fun backupCaderno(registros: List<RegistroCaderno>): String {
    validarRegistrosCaderno(registros)
    return Gson().toJson(
        BackupCaderno("AgroInteligencia", VERSAO_BACKUP_CADERNO, Instant.now().toString(), registros)
    )
}

/**
 * Lê e valida uma cópia antes de permitir qualquer substituição.
 * Rejeita versão desconhecida, campos ausentes, enum/data inválidos e IDs repetidos.
 */
fun restauraBackupCaderno(json: String): List<RegistroCaderno> {
    require(json.toByteArray(Charsets.UTF_8).size <= 5 * 1024 * 1024) { "Backup maior que 5 MB" }
    val raiz = JsonParser.parseString(json)
    require(raiz.isJsonObject) { "Formato inválido" }
    val obj = raiz.asJsonObject
    require(obj.get("aplicativo")?.asString == "AgroInteligencia") { "Aplicativo incompatível" }
    require(obj.get("versao_esquema")?.asInt == VERSAO_BACKUP_CADERNO) { "Versão incompatível" }
    require(obj.get("exportado_em")?.asString?.let { runCatching { Instant.parse(it) }.isSuccess } == true) {
        "Data de exportação inválida"
    }
    val elemento = obj.get("lancamentos")
    require(elemento != null && elemento.isJsonArray) { "Lançamentos ausentes" }
    require(elemento.asJsonArray.size() <= MAX_LANCAMENTOS_BACKUP) { "Muitos lançamentos" }
    val registros = try {
        Gson().fromJson(elemento, Array<RegistroCaderno>::class.java)?.toList()
            ?: error("Lançamentos inválidos")
    } catch (e: JsonParseException) {
        throw IllegalArgumentException("Lançamentos inválidos", e)
    }
    validarRegistrosCaderno(registros)
    return registros
}

private fun validarRegistrosCaderno(registros: List<RegistroCaderno>) {
    require(registros.size <= MAX_LANCAMENTOS_BACKUP) { "Muitos lançamentos" }
    require(registros.map { it.id }.distinct().size == registros.size) { "IDs repetidos" }
    registros.forEach { r ->
        require(r.id > 0L) { "ID inválido" }
        require(r.safra in 1900..2200) { "Safra inválida" }
        require(runCatching { LocalDate.parse(r.data) }.isSuccess) { "Data inválida" }
        require(r.descricao.length <= 2_000 && (r.unidade?.length ?: 0) <= 100) { "Texto muito longo" }
        listOfNotNull(r.area, r.quantidade, r.valor).forEach {
            require(it.isFinite() && it >= 0.0) { "Valor inválido" }
        }
    }
}

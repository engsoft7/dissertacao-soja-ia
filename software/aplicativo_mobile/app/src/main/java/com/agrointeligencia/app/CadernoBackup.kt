package com.agrointeligencia.app

import com.google.gson.Gson
import com.google.gson.JsonElement
import com.google.gson.JsonParser
import java.time.Instant
import java.time.LocalDate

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
 * Lê e valida a estrutura JSON antes da conversão. Gson pode criar objetos sem
 * executar os construtores Kotlin; por isso campos ausentes ou com tipo errado
 * precisam ser rejeitados antes de acessar as propriedades não nulas.
 */
fun restauraBackupCaderno(json: String): List<RegistroCaderno> {
    require(json.toByteArray(Charsets.UTF_8).size <= 5 * 1024 * 1024) { "Backup maior que 5 MB" }
    val raiz = try {
        JsonParser.parseString(json)
    } catch (e: RuntimeException) {
        throw IllegalArgumentException("JSON inválido", e)
    }
    require(raiz.isJsonObject) { "Formato inválido" }
    val obj = raiz.asJsonObject
    require(obj.get("aplicativo")?.let { it.isJsonPrimitive && it.asJsonPrimitive.isString && it.asString == "AgroInteligencia" } == true) {
        "Aplicativo incompatível"
    }
    require(obj.get("versao_esquema")?.let { inteiroJson(it) == VERSAO_BACKUP_CADERNO.toLong() } == true) {
        "Versão incompatível"
    }
    require(obj.get("exportado_em")?.let {
        it.isJsonPrimitive && it.asJsonPrimitive.isString &&
            runCatching { Instant.parse(it.asString) }.isSuccess
    } == true) { "Data de exportação inválida" }

    val elemento = obj.get("lancamentos")
    require(elemento != null && elemento.isJsonArray) { "Lançamentos ausentes" }
    require(elemento.asJsonArray.size() <= MAX_LANCAMENTOS_BACKUP) { "Muitos lançamentos" }
    elemento.asJsonArray.forEachIndexed { indice, item -> validarEstruturaLancamento(item, indice) }

    val registros = try {
        Gson().fromJson(elemento, Array<RegistroCaderno>::class.java)?.toList()
            ?: throw IllegalArgumentException("Lançamentos inválidos")
    } catch (e: RuntimeException) {
        throw IllegalArgumentException("Lançamentos inválidos", e)
    }
    validarRegistrosCaderno(registros)
    return registros
}

private fun inteiroJson(elemento: JsonElement): Long? {
    if (!elemento.isJsonPrimitive || !elemento.asJsonPrimitive.isNumber) return null
    val texto = elemento.asJsonPrimitive.asString
    if (!texto.matches(Regex("-?\\d+"))) return null
    return texto.toLongOrNull()
}

private fun validarEstruturaLancamento(item: JsonElement, indice: Int) {
    require(item.isJsonObject) { "Lançamento $indice inválido" }
    val obj = item.asJsonObject
    require(inteiroJson(obj.get("id") ?: return erroCampo(indice, "id"))?.let { it > 0L } == true) {
        "ID inválido no lançamento $indice"
    }
    require(inteiroJson(obj.get("safra") ?: return erroCampo(indice, "safra"))?.let { it in 1900L..2200L } == true) {
        "Safra inválida no lançamento $indice"
    }
    val tipo = obj.get("tipo")
    require(tipo != null && tipo.isJsonPrimitive && tipo.asJsonPrimitive.isString &&
        runCatching { TipoRegistro.valueOf(tipo.asString) }.isSuccess) {
        "Tipo inválido no lançamento $indice"
    }
    val data = obj.get("data")
    require(data != null && data.isJsonPrimitive && data.asJsonPrimitive.isString &&
        runCatching { LocalDate.parse(data.asString) }.isSuccess) {
        "Data inválida no lançamento $indice"
    }
    val descricao = obj.get("descricao")
    require(descricao != null && descricao.isJsonPrimitive && descricao.asJsonPrimitive.isString && descricao.asString.length <= 2_000) {
        "Descrição ausente ou inválida no lançamento $indice"
    }
    validarTextoOpcional(obj.get("unidade"), 100, "unidade", indice)
    listOf("area", "quantidade", "valor").forEach { campo ->
        val valor = obj.get(campo) ?: return@forEach
        require(valor.isJsonNull || (valor.isJsonPrimitive && valor.asJsonPrimitive.isNumber &&
            valor.asDouble.isFinite() && valor.asDouble >= 0.0)) {
            "Valor inválido em $campo no lançamento $indice"
        }
    }
}

private fun validarTextoOpcional(valor: JsonElement?, limite: Int, campo: String, indice: Int) {
    if (valor == null || valor.isJsonNull) return
    require(valor.isJsonPrimitive && valor.asJsonPrimitive.isString && valor.asString.length <= limite) {
        "Texto inválido em $campo no lançamento $indice"
    }
}

private fun erroCampo(indice: Int, campo: String): Nothing =
    throw IllegalArgumentException("Campo $campo ausente no lançamento $indice")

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

package cos.gateway
import rego.v1
default allow := false
allowed := ["diagram.render", "pdf.convert", "document.extract", "document.text", "office.create", "analytics.summary", "duckdb.summary", "ocr.pdf", "knowledge.collections", "model.list", "policy.health"]
allow if {
 input.operation in allowed
 input.effect in {"read", "local-processing"}
 input.external == false
}

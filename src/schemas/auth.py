from pydantic import BaseModel, Field

# Mesmo formato do campo de email do HTML, com domínio completo. Sem vírgula,
# espaço ou <>: "a,b@c.com" viraria dois destinatários no cabeçalho To.
_ROTULO = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
_EMAIL = rf"^[A-Za-z0-9.!#$%&'*+/=?^_`{{|}}~-]+@{_ROTULO}(?:\.{_ROTULO})+$"


class CodigoRequest(BaseModel):
    email: str = Field(max_length=254, pattern=_EMAIL)


class EntrarRequest(CodigoRequest):
    codigo: str = Field(pattern=r"^[0-9]{6}$")


class MensagemResponse(BaseModel):
    mensagem: str


class UsuarioResponse(BaseModel):
    email: str
    expira_em: int

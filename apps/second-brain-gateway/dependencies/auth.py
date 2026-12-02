from typing import Annotated

from fastapi.params import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

http_bearer = HTTPBearer()

CredentialsDependency = Annotated[
    HTTPAuthorizationCredentials,
    Depends(http_bearer),
]

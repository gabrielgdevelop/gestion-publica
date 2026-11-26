from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class AuthBurstThrottle(AnonRateThrottle):
    scope = "auth_burst"


class InteroperabilidadThrottle(UserRateThrottle):
    scope = "interoperabilidad"


class UploadDocsThrottle(UserRateThrottle):
    scope = "upload_docs"
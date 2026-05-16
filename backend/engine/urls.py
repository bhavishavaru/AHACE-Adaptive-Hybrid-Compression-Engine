# from django.urls import path
# from engine.views.data_views import (
#     api_compress,
#     api_decompress_download,
#     api_decompress_download_run,
#     api_decompress_verify,
#     api_download,
#     api_runs,
#     api_run_events,
# )

# urlpatterns = [
#     path("api/v1/compress", api_compress),
#     path("api/v1/decompress", api_decompress_verify),
#     path("api/v1/decompress-download", api_decompress_download),
#     path("api/v1/decompress-download/<int:run_id>", api_decompress_download_run),
#     path("api/v1/download/<int:run_id>", api_download),
#     path("api/v1/runs", api_runs),
#     path("api/v1/runs/<int:run_id>/events", api_run_events),
# ]
from django.urls import path
from engine.views.data_views import (
    api_compress,
    api_decompress_download,
    api_decompress_download_run,
    api_decompress_verify,
    api_download,
    api_runs,
    api_run_events,
)

urlpatterns = [
    path("api/v1/compress", api_compress),
    path("api/v1/decompress", api_decompress_verify),
    path("api/v1/decompress-download", api_decompress_download),
    path("api/v1/decompress-download/<int:run_id>", api_decompress_download_run),
    path("api/v1/download/<int:run_id>", api_download),
    path("api/v1/runs", api_runs),
    path("api/v1/runs/<int:run_id>/events", api_run_events),
]

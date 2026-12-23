from django.urls import path

from . import views, views_team

# Mounted under /dashboard/ by test_project/urls.py. Names are prefixed dash_
# so they cannot collide with the existing dashboard_* routes.
urlpatterns = [
    path("stock/", views.stock_page, name="dash_stock"),
    path("stock/restock/<slug:kind>/<int:pk>/", views.stock_restock, name="dash_restock"),
    path("team/", views_team.team_list, name="dash_team"),
    path("team/new/", views_team.team_edit, name="dash_team_new"),
    path("team/<int:pk>/", views_team.team_edit, name="dash_team_edit"),
    path("team/<int:pk>/delete/", views_team.team_delete, name="dash_team_delete"),
    path("media/", views.media_library, name="dash_media"),
    path("c/<slug:key>/", views.resource_list, name="dash_list"),
    path("c/<slug:key>/new/", views.resource_new, name="dash_new"),
    path("c/<slug:key>/bulk/", views.resource_bulk, name="dash_bulk"),
    path("c/<slug:key>/<int:pk>/", views.resource_edit, name="dash_edit"),
    path("c/<slug:key>/<int:pk>/delete/", views.resource_delete, name="dash_delete"),
    path("c/<slug:key>/<int:pk>/toggle/<slug:field>/", views.resource_toggle, name="dash_toggle"),
    path("c/<slug:key>/<int:pk>/set/<slug:field>/", views.resource_set, name="dash_set"),
]

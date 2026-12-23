from django.urls import path

from . import views

app_name = "supplements"

urlpatterns = [
    path("", views.home, name="home"),
    path("shop/", views.catalogue, name="shop"),
    path("deals/", views.deals, name="deals"),
    path("brands/", views.brand_list, name="brands"),
    path("brand/<slug:slug>/", views.brand, name="brand"),
    path("c/<slug:slug>/", views.category, name="category"),
    path("p/<slug:slug>/", views.product_detail, name="product_detail"),
    path("quick/<slug:slug>/", views.quick_view, name="quick_view"),
    path("api/suggest/", views.suggest, name="suggest"),
    path("api/cards/", views.cards, name="cards"),
    path("wishlist/", views.wishlist, name="wishlist"),
    path("track/", views.track_order, name="track"),
    path("cart/add/", views.cart_add, name="cart_add"),
]

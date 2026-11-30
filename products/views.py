from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ProductForm
from .models import Product, ProductImage


def _save_images(request, product):
    for f in request.FILES.getlist("images"):
        if f.content_type.startswith("image/"):
            ProductImage.objects.create(product=product, image=f)


@login_required
def product_list(request):
    products = Product.objects.filter(user=request.user).prefetch_related("images")
    return render(request, "products/list.html", {"products": products})


@login_required
def product_create(request):
    form = ProductForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        product = form.save(commit=False)
        product.user = request.user
        product.save()
        _save_images(request, product)
        return redirect("product_detail", pk=product.pk)
    return render(request, "products/form.html", {"form": form, "page_title": "Add product"})


@login_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk, user=request.user)
    form = ProductForm(request.POST or None, instance=product)
    if request.method == "POST" and form.is_valid():
        form.save()
        _save_images(request, product)
        return redirect("product_detail", pk=product.pk)
    return render(request, "products/form.html", {"form": form, "page_title": "Edit product"})


@login_required
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk, user=request.user)
    return render(request, "products/detail.html", {"product": product})


@login_required
@require_POST
def product_delete(request, pk):
    get_object_or_404(Product, pk=pk, user=request.user).delete()
    return redirect("product_list")


@login_required
@require_POST
def image_delete(request, pk):
    image = get_object_or_404(ProductImage, pk=pk, product__user=request.user)
    product_id = image.product_id
    image.image.delete(save=False)
    image.delete()
    return redirect("product_detail", pk=product_id)
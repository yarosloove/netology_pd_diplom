class UserTypeRedirectMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        return response

    def process_view(self, request, view_func, view_args, view_kwargs):
        if not request.user.is_authenticated:
            return None

        current_path = request.path

        if request.user.is_buyer() and current_path == '/buyer/catalog/':
            return None
        elif request.user.is_shop() and current_path == '/supplier/dashboard/':
            return None

        if request.user.is_buyer() and current_path.startswith('/supplier/'):
            from django.shortcuts import redirect
            return redirect('buyer-catalog')

        elif request.user.is_shop() and current_path.startswith('/buyer/'):

            allowed_paths = ['/buyer/catalog/', '/buyer/product/', '/buyer/shops/']
            if not any(current_path.startswith(path) for path in allowed_paths):
                from django.shortcuts import redirect
                return redirect('supplier-dashboard')

        return None

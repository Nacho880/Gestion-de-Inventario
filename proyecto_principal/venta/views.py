from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse, HttpResponse, FileResponse
from home.models import Venta, Producto, Codigo, DetalleVenta, Categoria, Reembolso, ReembolsoDetalle, ConfiguracionBoleta
from .forms import VentaForm, DetalleVentaForm
from decimal import Decimal
from django.db import transaction
from django.forms import modelformset_factory
from django.views.decorators.http import require_POST, require_GET, require_http_methods
from django.core.paginator import Paginator
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import get_user_model
from django.db.models import Q
from io import BytesIO
import xlsxwriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
from datetime import datetime, time
from django.db import models
from django.utils import timezone
from usuario.models import Usuario
from reportlab.lib.units import mm
from django.urls import reverse
from django.utils.dateparse import parse_date
from django.contrib.auth.decorators import user_passes_test

# --- Utilidades de carrito en sesión ---
def get_cart(request):
    carrito = request.session.get('carrito_venta', [])
    if 'carrito_venta' not in request.session:
        request.session['carrito_venta'] = []
        request.session.modified = True
        carrito = []
    return carrito

def save_cart(request, cart):
    request.session['carrito_venta'] = cart
    request.session.modified = True

def clear_cart(request):
    if 'carrito_venta' in request.session:
        del request.session['carrito_venta']
    request.session.modified = True

def get_producto_or_none(producto_id):
    try:
        return Producto.objects.get(id_producto=producto_id)
    except Producto.DoesNotExist:
        return None

# --- Vistas de Carrito ---
def ventas(request):
    mostrar = int(request.GET.get('mostrar', 5))
    orden = request.GET.get('orden', 'desc')
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')
    search_query = request.GET.get('search', '').strip()
    filter_estados = request.GET.getlist('filter_estado')

    ventas_qs = Venta.objects.filter(eliminado=False)
    if fecha_inicio:
        fecha_inicio_parsed = parse_date(fecha_inicio)
        if fecha_inicio_parsed:
            # Incluir desde el inicio del día
            fecha_inicio_datetime = timezone.make_aware(datetime.combine(fecha_inicio_parsed, time.min))
            ventas_qs = ventas_qs.filter(fecha__gte=fecha_inicio_datetime)
    if fecha_fin:
        fecha_fin_parsed = parse_date(fecha_fin)
        if fecha_fin_parsed:
            # Incluir hasta el final del día
            fecha_fin_datetime = timezone.make_aware(datetime.combine(fecha_fin_parsed, time.max))
            ventas_qs = ventas_qs.filter(fecha__lte=fecha_fin_datetime)
    if filter_estados:
        ventas_qs = ventas_qs.filter(estado__in=filter_estados)
    if search_query:
        # Buscar por nombre de producto en los detalles de venta
        ventas_qs = ventas_qs.filter(
            Q(detalles__producto__nombre__icontains=search_query)
        ).distinct()

    if orden == 'asc':
        lista_ventas = ventas_qs.order_by('fecha', 'id_venta')
    else:
        lista_ventas = ventas_qs.order_by('-fecha', '-id_venta')
    nombre_usuario = request.session.get('usuario_nombre', 'Invitado')

    # Inicializar carrito explícitamente
    if 'carrito_venta' not in request.session:
        request.session['carrito_venta'] = []
        request.session.modified = True

    # Carrito actual en sesión
    carrito = get_cart(request)
    if carrito is None or not isinstance(carrito, list):
        carrito = []
        save_cart(request, carrito)

    productos_carrito = []
    total_carrito = Decimal('0.00')
    for item in carrito:
        try:
            producto = Producto.objects.get(id_producto=item['producto_id'])
            precio = item.get('precio', producto.precio_unitario)
            subtotal = Decimal(str(precio)) * item['cantidad']
            productos_carrito.append({
                'producto': producto,
                'cantidad': item['cantidad'],
                'precio': float(precio),
                'subtotal': float(subtotal)
            })
            total_carrito += subtotal
        except Producto.DoesNotExist:
            continue

    productos = Producto.objects.all()
    categorias = Categoria.objects.all()

    ventas_con_detalles = []
    for venta in lista_ventas:
        # Actualizar el estado de la venta antes de mostrarla
        venta.actualizar_estado()
        # Precargar reembolsos para evitar consultas N+1
        list(venta.reembolsos.all())
        detalles = []
        total_venta = Decimal('0.00')
        
        # Mostrar todos los detalles con la cantidad actual (igual que en editar_venta)
        # Incluir detalles incluso si cantidad es 0 (para ventas completamente reembolsadas)
        for d in venta.detalles.select_related('producto').all():
            # Mostrar la cantidad actual del detalle directamente (puede ser 0 si está completamente reembolsado)
            cantidad_mostrar = d.cantidad
            
            # Mostrar siempre el detalle, incluso si cantidad_mostrar es 0
            subtotal = cantidad_mostrar * d.precio_unitario
            detalles.append({
                'producto': d.producto,
                'cantidad': cantidad_mostrar,
                'precio_unitario': float(d.precio_unitario),
                'subtotal': float(subtotal),
            })
            total_venta += subtotal
        ventas_con_detalles.append({
            'venta': venta,
            'detalles': detalles,
            'total_venta': float(total_venta),
        })

    page_number = request.GET.get('page', 1)
    paginator = Paginator(ventas_con_detalles, mostrar)
    page_obj = paginator.get_page(page_number)

    # Calcular total de ventas filtradas
    total_ventas = ventas_qs.aggregate(total=models.Sum('total_venta'))['total'] or 0

    context = {
        'ventas': lista_ventas,
        'ventas_con_detalles': page_obj.object_list,
        'page_obj': page_obj,
        'paginator': paginator,
        'nombre_usuario': nombre_usuario,
        'carrito': productos_carrito,
        'total_carrito': float(total_carrito),
        'productos': productos,
        'categorias': categorias,
        'mostrar': mostrar,
        'orden': orden,
        'filter_estados': filter_estados,
        'total_ventas': total_ventas,
    }
    
    # Si es una petición AJAX, devolver solo el contenido de la tabla
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return render(request, 'venta/partials/table_content.html', context)
    
    return render(request, 'venta/ventas.html', context)

@require_POST
def agregar_a_carrito(request):
    if request.method == 'POST':
        producto_id = request.POST.get('producto_id')
        if not producto_id or not producto_id.isdigit():
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Debes seleccionar un producto válido.'
                })
            else:
                messages.error(request, 'Debes seleccionar un producto válido.')
                return redirect('ventas')
        try:
            cantidad = int(request.POST.get('cantidad', 1))
        except (TypeError, ValueError):
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Cantidad inválida.'
                })
            else:
                messages.error(request, 'Cantidad inválida.')
                return redirect('ventas')
        if cantidad <= 0:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'La cantidad debe ser mayor a cero.'
                })
            else:
                messages.error(request, 'La cantidad debe ser mayor a cero.')
                return redirect('ventas')
        producto = get_producto_or_none(producto_id)
        if not producto:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Producto no encontrado.'
                })
            else:
                messages.error(request, 'Producto no encontrado.')
                return redirect('ventas')
        if producto.stock_actual < cantidad:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Stock insuficiente para el producto.'
                })
            else:
                messages.error(request, 'Stock insuficiente para el producto.')
                return redirect('ventas')
        # Obtener el carrito actual
        carrito = get_cart(request)
        # Buscar si el producto ya está en el carrito
        producto_en_carrito = False
        for item in carrito:
            if item['producto_id'] == producto.id_producto:
                # Si ya existe, reemplazar la cantidad (no sumar)
                item['cantidad'] = cantidad
                producto_en_carrito = True
                break
        # Si no existe, agregarlo
        if not producto_en_carrito:
            carrito.append({
                'producto_id': producto.id_producto, 
                'cantidad': cantidad,
                'precio': float(producto.precio_unitario)
            })
        save_cart(request, carrito)
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'{producto.nombre} agregado al carrito.'
            })
        else:
            messages.success(request, f'{producto.nombre} agregado al carrito.')
            return redirect('ventas')
    return redirect('ventas')

@require_POST
def editar_carrito_precio(request, producto_id):
    if request.method == 'POST':
        try:
            nuevo_precio = float(request.POST.get('precio', 0))
            print(f"DEBUG - Editando precio carrito venta: producto_id={producto_id}, nuevo_precio={nuevo_precio}")
        except (TypeError, ValueError):
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Precio inválido.'
                })
            messages.error(request, 'Precio inválido.')
            return redirect('ventas')
        if nuevo_precio < 0:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'El precio debe ser mayor o igual a cero.'
                })
            messages.error(request, 'El precio debe ser mayor o igual a cero.')
            return redirect('ventas')
        producto = get_producto_or_none(producto_id)
        if not producto:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Producto no encontrado.'
                })
            messages.error(request, 'Producto no encontrado.')
            return redirect('ventas')
        
        carrito = get_cart(request)
        print(f"DEBUG - Carrito antes de editar precio: {carrito}")
        for item in carrito:
            if str(item['producto_id']) == str(producto_id):
                item['precio'] = nuevo_precio
                print(f"DEBUG - Precio actualizado para producto {producto_id}: {nuevo_precio}")
                break
        save_cart(request, carrito)
        print(f"DEBUG - Carrito después de editar precio: {get_cart(request)}")
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': 'Precio editado correctamente en el carrito.'
            })
        else:
            messages.success(request, 'Precio editado correctamente en el carrito.')
            return redirect('ventas')
    return redirect('ventas')

@require_POST
def eliminar_de_carrito(request, producto_id):
    carrito = get_cart(request)
    carrito = [item for item in carrito if str(item['producto_id']) != str(producto_id)]
    save_cart(request, carrito)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'message': 'Producto eliminado del carrito.'})
    messages.success(request, 'Producto eliminado del carrito.')
    return redirect('ventas')

@require_POST
def editar_carrito(request, producto_id):
    if request.method == 'POST':
        try:
            nueva_cantidad = int(request.POST.get('cantidad', 1))
            print(f"DEBUG - Editando carrito venta: producto_id={producto_id}, nueva_cantidad={nueva_cantidad}")
        except (TypeError, ValueError):
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Cantidad inválida.'
                })
            messages.error(request, 'Cantidad inválida.')
            return redirect('ventas')
        if nueva_cantidad <= 0:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'La cantidad debe ser mayor a cero.'
                })
            messages.error(request, 'La cantidad debe ser mayor a cero.')
            return redirect('ventas')
        producto = get_producto_or_none(producto_id)
        if not producto:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Producto no encontrado.'
                })
            messages.error(request, 'Producto no encontrado.')
            return redirect('ventas')
        
        # Validación de stock para ventas
        if producto.stock_actual < nueva_cantidad:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': f'Stock insuficiente para {producto.nombre}. Stock disponible: {producto.stock_actual}'
                })
            messages.error(request, f'Stock insuficiente para {producto.nombre}. Stock disponible: {producto.stock_actual}')
            return redirect('ventas')
        
        carrito = get_cart(request)
        print(f"DEBUG - Carrito antes de editar: {carrito}")
        for item in carrito:
            if str(item['producto_id']) == str(producto_id):
                item['cantidad'] = nueva_cantidad
                # Mantener el precio si existe, sino usar el precio del producto
                if 'precio' not in item:
                    producto = get_producto_or_none(producto_id)
                    if producto:
                        item['precio'] = float(producto.precio_unitario)
                print(f"DEBUG - Cantidad actualizada para producto {producto_id}: {nueva_cantidad}")
                break
        save_cart(request, carrito)
        print(f"DEBUG - Carrito después de editar: {get_cart(request)}")
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': 'Cantidad editada correctamente en el carrito.'
            })
        else:
            messages.success(request, 'Cantidad editada correctamente en el carrito.')
            return redirect('ventas')
    return redirect('ventas')

@require_POST
def finalizar_venta(request):
    carrito = get_cart(request)
    print(f"DEBUG - Carrito al finalizar venta: {carrito}")
    
    if not carrito:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': 'El carrito está vacío.'
            })
        messages.error(request, 'El carrito está vacío.')
        return redirect('ventas')
    try:
        with transaction.atomic():
            usuario_id = request.session.get('usuario_id')
            usuario = None
            if usuario_id:
                from usuario.models import Usuario
                try:
                    usuario = Usuario.objects.get(id_usuario=usuario_id)
                except Usuario.DoesNotExist:
                    pass
            venta = Venta.objects.create(
                usuario=usuario,
                observaciones=request.POST.get('observaciones', '')
            )
            total_venta = Decimal('0.00')
            for item in carrito:
                print(f"DEBUG - Procesando item del carrito: {item}")
                producto = Producto.objects.get(id_producto=item['producto_id'])
                precio = Decimal(str(item.get('precio', producto.precio_unitario)))
                
                # Verificar stock antes de crear el detalle
                cantidad = item['cantidad']
                if producto.stock_actual < cantidad:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': f'Stock insuficiente para {producto.nombre}. Stock disponible: {producto.stock_actual}, necesario: {cantidad}'
                        })
                    messages.error(request, f'Stock insuficiente para {producto.nombre}. Stock disponible: {producto.stock_actual}, necesario: {cantidad}')
                    return redirect('ventas')
                
                print(f"DEBUG - Creando detalle: {producto.nombre}, cantidad: {cantidad}, precio: {precio}")
                detalle = DetalleVenta.objects.create(
                    venta=venta,
                    producto=producto,
                    cantidad=cantidad,
                    precio_unitario=precio,
                    subtotal=precio * cantidad,
                    estado='ACTIVO'
                )
                total_venta += detalle.subtotal
                # Restar stock inmediatamente al crear la venta
                producto.stock_actual -= cantidad
                producto.save()
            venta.total_venta = total_venta
            venta.asignar_numero_venta()
            venta.save()
            clear_cart(request)
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f'Venta #{venta.id_venta} creada exitosamente.'
                })
            messages.success(request, f'Venta #{venta.id_venta} creada exitosamente.')
            return redirect('ventas')
    except Exception as e:
        print(f"DEBUG - Error en finalizar_venta: {str(e)}")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': f'Error al crear la venta: {str(e)}'
            })
        messages.error(request, f'Error al crear la venta: {str(e)}')
        return redirect('ventas')

def agregar_venta(request):
    if request.method == 'POST':
        form = VentaForm(request.POST)
        if form.is_valid():
            producto = form.cleaned_data['producto']
            cantidad = form.cleaned_data['cantidad']
            observaciones = form.cleaned_data.get('observaciones', '')

            if producto.stock_actual < cantidad:
                return redirect('ventas')

            Venta.objects.create(
                id_producto=producto,
                cantidad=cantidad,
                observaciones=observaciones,
            )
            producto.stock_actual -= cantidad
            producto.save()

            request.session['detalle_venta'] = {'producto_id': producto.id_producto, 'cantidad': cantidad}
            messages.success(request, "Venta agregada correctamente.")
        else:
            return redirect('ventas')

    return redirect('ventas')

def eliminar_venta(request, id):
    if request.method == 'POST':
        try:
            venta = get_object_or_404(Venta, id_venta=id)
            with transaction.atomic():
                # Devolver el stock porque ya se restó al crear la venta
                for detalle in venta.detalles.all():
                    producto = detalle.producto
                    producto.stock_actual += detalle.cantidad
                    producto.save()

                # Eliminar reembolsos asociados primero
                venta.reembolsos.all().delete()

                # NO eliminar los detalles de la venta físicamente
                # Los detalles se mantienen para poder restaurar la venta
                # Solo marcar la venta como eliminada

                # Usar soft delete en lugar de eliminación física
                venta.soft_delete()

                # Nota: No reorganizar números automáticamente para evitar conflictos
                # Los números se asignarán correctamente en la siguiente venta

            return JsonResponse({
                'success': True,
                'message': 'Venta eliminada correctamente.',
                'venta_id': id
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error al eliminar la venta: {str(e)}'
            })
    return JsonResponse({
        'success': False,
        'message': 'Método no permitido.'
    })

def restaurar_venta(request, id):
    if request.method == 'POST':
        try:
            venta = get_object_or_404(Venta.all_objects, id_venta=id)
            with transaction.atomic():
                # Restaurar la venta
                venta.restore()

                # Restar el stock porque se devolvió cuando se eliminó la venta
                for detalle in venta.detalles.all():
                    producto = detalle.producto
                    # Verificar stock disponible
                    if producto.stock_actual < detalle.cantidad:
                        return JsonResponse({
                            'success': False,
                            'message': f'Stock insuficiente para {producto.nombre}. Stock disponible: {producto.stock_actual}, necesario: {detalle.cantidad}'
                        })
                    producto.stock_actual -= detalle.cantidad
                    producto.save()

            return JsonResponse({
                'success': True,
                'message': 'Venta restaurada correctamente.'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error al restaurar la venta: {str(e)}'
            })
    return JsonResponse({
        'success': False,
        'message': 'Método no permitido.'
    })

def validar_producto(request):
    nombre_o_codigo = request.GET.get('producto', '').strip()
    producto = Producto.objects.filter(nombre__iexact=nombre_o_codigo).first()
    if not producto:
        codigo_obj = Codigo.objects.filter(codigo__iexact=nombre_o_codigo).first()
        if codigo_obj:
            producto = Producto.objects.filter(id_producto=codigo_obj.id_producto.id_producto).first()
    if producto:
        return JsonResponse({
            'existe': True,
            'stock': producto.stock_actual,
            'stock_minimo': producto.stock_minimo if producto.stock_minimo is not None else None
        })
    return JsonResponse({'existe': False})

@require_GET
def validar_codigo(request):
    codigo = request.GET.get('codigo', '').strip()
    if codigo:
        try:
            producto = Producto.objects.get(codigo__codigo=codigo)
            return JsonResponse({
                'existe': True,
                'nombre': producto.nombre,
                'precio': float(producto.precio_unitario)
            })
        except Producto.DoesNotExist:
            return JsonResponse({'existe': False})
    return JsonResponse({'existe': False})

def editar_venta(request, id):
    venta = get_object_or_404(Venta, id_venta=id)

    # Actualizar el estado de la venta antes de mostrar la página
    venta.actualizar_estado()
    venta.refresh_from_db()

    # Obtener detalles y actualizar sus estados
    detalles = venta.detalles.select_related('producto').all()
    for detalle in detalles:
        detalle.actualizar_estado()
        detalle.refresh_from_db()

    if request.method == 'POST':
        with transaction.atomic():
            total_reembolso = Decimal('0.00')
            venta_modificada = False
            reembolso_items = []
            cambios_detallados = []

            for detalle in detalles:
                nueva_cantidad_str = request.POST.get(f'cantidad_{detalle.id_detalle}', '0')
                nueva_cantidad = int(nueva_cantidad_str) if nueva_cantidad_str.isdigit() else 0
                cantidad_original = detalle.cantidad

                if nueva_cantidad < 0:
                    messages.error(request, 'La cantidad no puede ser negativa.')
                    return redirect('ventas')

                # Comparación más robusta
                if nueva_cantidad != cantidad_original:
                    venta_modificada = True
                    cantidad_reembolso = cantidad_original - nueva_cantidad

                    if cantidad_reembolso > 0:  # Hay reembolso
                        # Devolver stock porque ya se restó al crear la venta
                        detalle.producto.stock_actual += cantidad_reembolso
                        detalle.producto.save()
                        # Calcular monto reembolsado
                        monto_reembolso = cantidad_reembolso * detalle.precio_unitario
                        total_reembolso += monto_reembolso
                        # Guardar para crear el registro de reembolso
                        reembolso_items.append({
                            'producto': detalle.producto,
                            'cantidad': cantidad_reembolso,
                            'monto': monto_reembolso
                        })
                        # Actualizar detalle
                        detalle.cantidad = nueva_cantidad
                        detalle.subtotal = nueva_cantidad * detalle.precio_unitario
                        detalle.estado = 'Parcialmente Reembolsado' if nueva_cantidad > 0 else 'Reembolsado'
                        detalle.save()

                        cambios_detallados.append(f"Reembolso de {cantidad_reembolso} unidades de {detalle.producto.nombre}")

                    elif nueva_cantidad > cantidad_original:  # Aumentar cantidad
                        diferencia_agregar = nueva_cantidad - cantidad_original
                        # Restar stock porque ya se restó al crear la venta
                        if detalle.producto.stock_actual < diferencia_agregar:
                            messages.error(request, f'Stock insuficiente para {detalle.producto.nombre}. Stock disponible: {detalle.producto.stock_actual}, necesitas: {diferencia_agregar}')
                            return redirect('ventas')
                        detalle.producto.stock_actual -= diferencia_agregar
                        detalle.producto.save()
                        # Actualizar detalle
                        detalle.cantidad = nueva_cantidad
                        detalle.subtotal = nueva_cantidad * detalle.precio_unitario
                        detalle.estado = 'ACTIVO'
                        detalle.save()

                        cambios_detallados.append(f"Agregadas {diferencia_agregar} unidades de {detalle.producto.nombre}")

            if venta_modificada:
                # Crear registro de reembolso si corresponde
                if reembolso_items:
                    usuario_id = request.session.get('usuario_id')
                    if usuario_id:
                        try:
                            usuario = Usuario.objects.get(id_usuario=usuario_id)
                        except Usuario.DoesNotExist:
                            usuario = None
                    else:
                        usuario = None

                    reembolso = Reembolso.objects.create(
                        venta=venta,
                        usuario=usuario,
                        observaciones=request.POST.get('observaciones', ''),
                        total_devuelto=total_reembolso
                    )

                    # Asignar automáticamente el número de reembolso
                    reembolso.asignar_numero_reembolso()

                    for item in reembolso_items:
                        ReembolsoDetalle.objects.create(
                            reembolso=reembolso,
                            producto=item['producto'],
                            cantidad=item['cantidad'],
                            monto=item['monto']
                        )
                        # Debug: verificar que se creó correctamente
                        # print(f"ReembolsoDetalle creado: venta={reembolso.venta.id_venta}, producto={item['producto'].id_producto}, cantidad={item['cantidad']}")

                # Actualizar observaciones de la venta
                venta.observaciones = request.POST.get('observaciones', '')

                # Actualizar total de la venta
                venta.actualizar_total()

                # Actualizar estado de la venta usando el método del modelo
                venta.actualizar_estado()

                # Guardar la venta
                venta.save()

                # Mensaje de éxito más detallado
                if total_reembolso > 0:
                    mensaje = f'Venta editada correctamente. Reembolso total: ${total_reembolso:.2f}'
                    if cambios_detallados:
                        mensaje += f' ({", ".join(cambios_detallados)})'
                    messages.success(request, mensaje)
                else:
                    mensaje = 'Venta editada correctamente.'
                    if cambios_detallados:
                        mensaje += f' ({", ".join(cambios_detallados)})'
                    messages.success(request, mensaje)
            else:
                # Aunque no haya cambios en cantidades, guardar las observaciones si se modificaron
                observaciones_actuales = venta.observaciones or ''
                observaciones_nuevas = request.POST.get('observaciones', '')

                if observaciones_actuales != observaciones_nuevas:
                    venta.observaciones = observaciones_nuevas
                    venta.save()
                    messages.success(request, 'Observaciones actualizadas correctamente.')
                else:
                    messages.info(request, 'No se realizaron cambios en la venta.')
            return redirect(reverse('ventas') + '?actualizado=1')
    return render(request, 'venta/editar_venta.html', {
        'venta': venta,
        'detalles': detalles,
    })

@csrf_exempt
@require_POST
def editar_venta_ajax(request, id):
    import json
    venta = get_object_or_404(Venta, id_venta=id)
    try:
        data = json.loads(request.body)
        cantidades = data.get('cantidades', [])
        observaciones = data.get('observaciones', '')
        fecha = data.get('fecha', None)
        detalles = list(venta.detalles.select_related('producto').all())
        if len(cantidades) != len(detalles):
            return JsonResponse({'success': False, 'error': 'Cantidad de productos no coincide.'})
        # Validar stock
        for idx, detalle in enumerate(detalles):
            nueva_cantidad = int(cantidades[idx])
            producto = detalle.producto
            stock_disponible = producto.stock_actual + detalle.cantidad
            if nueva_cantidad > stock_disponible:
                return JsonResponse({'success': False, 'error': f'Stock insuficiente para {producto.nombre}.'})
        # Actualizar detalles y stock (el stock ya se restó al crear la venta)
        for idx, detalle in enumerate(detalles):
            nueva_cantidad = int(cantidades[idx])
            producto = detalle.producto
            producto.stock_actual += detalle.cantidad  # devolver stock anterior
            producto.stock_actual -= nueva_cantidad    # restar nuevo
            producto.save()
            detalle.cantidad = nueva_cantidad
            detalle.save()
        venta.observaciones = observaciones
        if fecha:
            venta.fecha = fecha
        venta.save()
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@require_GET
def autocomplete_productos(request):
    query = request.GET.get('q', '').strip()
    categoria_id = request.GET.get('categoria')

    # Optimizar consultas con select_related y prefetch_related
    productos = Producto.objects.select_related('id_categoria').prefetch_related('codigo_set')

    # Si no hay query, devolver todos los productos
    if not query:
        if categoria_id:
            productos = productos.filter(id_categoria_id=categoria_id)
        productos = productos.order_by('nombre')[:5]

        results = []
        for p in productos:
            codigo = p.codigo_set.first()
            results.append({
                'id': p.id_producto,
                'nombre': p.nombre,
                'codigo': codigo.codigo if codigo else '',
                'precio_venta': float(p.precio_unitario),
                'stock': p.stock_actual,
                'categoria': p.id_categoria.nombre if p.id_categoria else None
            })
        return JsonResponse({'results': results})


@require_GET
def obtener_estado_venta(request, id_venta):
    """Vista AJAX para obtener el estado actualizado de una venta y sus detalles"""
    try:
        venta = get_object_or_404(Venta, id_venta=id_venta)

        # Actualizar el estado de la venta
        venta.actualizar_estado()
        venta.refresh_from_db()

        # Obtener el estado actualizado de los detalles
        detalles_estado = []
        for detalle in venta.detalles.all():
            detalle.actualizar_estado()
            detalle.refresh_from_db()
            detalles_estado.append({
                'id_detalle': detalle.id_detalle,
                'estado': detalle.estado,
                'cantidad': detalle.cantidad,
                'subtotal': float(detalle.subtotal)
            })

        return JsonResponse({
            'success': True,
            'venta_estado': venta.estado,
            'total_venta': float(venta.total_venta),
            'detalles': detalles_estado
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error al obtener el estado de la venta: {str(e)}'
        })

def boleta_venta(request, id_venta):
    # Leer configuración desde la base de datos
    config = ConfiguracionBoleta.objects.first()
    NEGOCIO_NOMBRE = config.nombre if config and config.nombre else ""
    NEGOCIO_DIRECCION = config.direccion if config and config.direccion else ""
    NEGOCIO_FONO = config.fono if config and config.fono else ""
    NEGOCIO_RUT = config.rut if config and config.rut else ""
    LOGO_PATH = config.logo.path if config and config.logo else None

    venta = get_object_or_404(Venta, id_venta=id_venta)
    detalles = venta.detalles.select_related('producto').all()
    usuario = venta.usuario.nombre_usuario if venta.usuario else '—'
    observaciones = venta.observaciones or '—'
    # Convertir la fecha a la zona horaria local antes de formatear
    from django.utils import timezone
    fecha_local = timezone.localtime(venta.fecha) if timezone.is_aware(venta.fecha) else venta.fecha
    fecha = fecha_local.strftime('%d-%m-%Y') if hasattr(fecha_local, 'strftime') else str(fecha_local)
    numero_venta_mostrar = venta.numero_venta if venta.numero_venta else venta.id_venta
    nro_boleta = str(numero_venta_mostrar).zfill(6)

    correo = config.correo if config and config.correo else ""
    sitio_web = config.sitio_web if config and config.sitio_web else ""
    mensaje_pie = config.mensaje_pie if config and config.mensaje_pie else ""

    from io import BytesIO
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    # Función auxiliar para dibujar el logo como fondo/watermark
    def dibujar_logo_fondo():
        if LOGO_PATH:
            try:
                from reportlab.lib.utils import ImageReader
                logo = ImageReader(LOGO_PATH)
                logo_width, logo_height = logo.getSize()
                # Hacer el logo más grande como fondo (aproximadamente 60% del ancho de la página)
                max_logo_width = width * 0.6
                scale = max_logo_width / logo_width if logo_width > 0 else 1
                display_width = logo_width * scale
                display_height = logo_height * scale
                x = (width - display_width) / 2
                y_logo = (height - display_height) / 2  # Centrar verticalmente
                
                # Guardar el estado actual para aplicar transparencia
                p.saveState()
                # Aplicar transparencia al logo (0.15 = 15% de opacidad, muy sutil)
                p.setFillAlpha(0.15)
                # Dibujar el logo como fondo
                p.drawImage(logo, x, y_logo, width=display_width, height=display_height, mask='auto')
                # Restaurar el estado (sin transparencia para el resto del contenido)
                p.restoreState()
            except Exception as e:
                pass  # Si hay error con el logo, continuar sin él
    
    # Dibujar logo como fondo en la primera página
    dibujar_logo_fondo()
    
    # No mostrar texto del encabezado, solo el logo como fondo
    y = height - 40  # Empezar desde arriba para el contenido
    # Fecha y boleta
    p.setFont("Helvetica-Bold", 12)
    p.drawString(40, y, f"Fecha: {fecha}")
    p.drawString(220, y, f"N° Boleta: {nro_boleta}")
    y -= 18
    # Vendedor solo si hay nombre
    if usuario and usuario != '—':
        p.setFont("Helvetica", 10)
        p.drawString(40, y, f"Vendedor: {usuario}")
        y -= 15
    # Tabla de productos
    p.setFont("Helvetica-Bold", 10)
    x_producto = 60
    x_cant = x_producto + 140
    x_unit = x_cant + 50
    x_subt = x_unit + 70
    p.drawString(x_producto, y, "Producto")
    p.drawString(x_cant, y, "Cant.")
    p.drawString(x_unit, y, "P.Unitario")
    p.drawString(x_subt, y, "Subtotal")
    y -= 12
    p.setFont("Helvetica", 10)
    p.line(40, y, 500, y)
    y -= 10
    total = 0
    for det in detalles:
        if det.cantidad == 0:
            continue
        if y < 80:
            p.showPage()
            # Dibujar logo como fondo en cada nueva página
            dibujar_logo_fondo()
            y = height - 40
        p.drawString(x_producto, y, str(det.producto.nombre))
        p.drawRightString(x_cant + 40, y, str(det.cantidad))
        p.drawRightString(x_unit + 60, y, f"${det.precio_unitario:,.0f}")
        p.drawRightString(x_subt + 60, y, f"${det.subtotal:,.0f}")
        total += det.subtotal
        y -= 15
    y -= 10
    # Totales
    p.setFont("Helvetica-Bold", 14)
    p.drawCentredString(width/2, y, "TOTAL A PAGAR")
    y -= 20
    p.setFont("Helvetica-Bold", 18)
    p.drawCentredString(width/2, y, f"${total:,.0f}")
    y -= 25
    p.setFont("Helvetica-Oblique", 9)
    p.setFillGray(0.4)
    p.drawCentredString(width/2, y, "IVA incluido en el precio")
    y -= 13
    p.drawCentredString(width/2, y, "Documento interno. No válido como boleta electrónica SII.")
    y -= 13
    if mensaje_pie:
        p.setFont("Helvetica", 10)
        p.setFillGray(0)
        p.drawCentredString(width/2, y, mensaje_pie)
    p.setFillGray(0)
    p.showPage()
    p.save()
    buffer.seek(0)
    return FileResponse(buffer, as_attachment=False, filename=f'boleta_venta_{numero_venta_mostrar}.pdf', content_type='application/pdf')


def eliminar_historial_ventas(request):
    # Verificar si el usuario está autenticado usando el sistema personalizado
    if not request.session.get('usuario_id'):
        return redirect('login')

    # Verificar que el usuario existe en la base de datos
    try:
        usuario = Usuario.objects.get(id_usuario=request.session.get('usuario_id'))
    except Usuario.DoesNotExist:
        messages.error(request, 'Usuario no encontrado.')
        return redirect('login')
    if request.method == 'POST':
        cantidad = request.POST.get('cantidad')
        custom_cantidad = request.POST.get('custom_cantidad')
        if cantidad == 'all':
            DetalleVenta.objects.all().delete()
            Venta.objects.all().delete()
            messages.success(request, '¡Historial de ventas eliminado correctamente!')
        else:
            try:
                n = int(custom_cantidad) if cantidad == 'custom' and custom_cantidad else int(cantidad)
                ids = list(Venta.objects.order_by('fecha').values_list('id_venta', flat=True)[:n])
                ventas_a_borrar = Venta.objects.filter(id_venta__in=ids)
                DetalleVenta.objects.filter(venta__in=ventas_a_borrar).delete()
                ventas_a_borrar.delete()
                messages.success(request, f'¡Se eliminaron las últimas {n} ventas correctamente!')
            except Exception:
                messages.error(request, 'No se pudo eliminar la cantidad seleccionada. Intenta nuevamente.')
    return redirect('ventas')


def configurar_boleta(request):
    """Vista para configurar el formato de boleta"""
    if not request.session.get('usuario_id'):
        return redirect('login')
    
    try:
        usuario = Usuario.objects.get(id_usuario=request.session.get('usuario_id'))
    except Usuario.DoesNotExist:
        messages.error(request, 'Usuario no encontrado.')
        return redirect('login')
    
    # Obtener o crear la configuración (sin valores por defecto)
    config = ConfiguracionBoleta.objects.first()
    if not config:
        config = ConfiguracionBoleta.objects.create(
            nombre='',
            direccion='',
            fono='',
            rut='',
            correo='',
            sitio_web='',
            mensaje_pie=''
        )
    else:
        # Limpiar valores por defecto antiguos si existen
        valores_por_defecto = {
            'nombre': ['Mi Negocio', 'Ferretería El Ingeniero'],
            'direccion': ['Dirección del negocio', 'Av. Principal 123, Ciudad'],
            'fono': ['Teléfono de contacto', 'Fono: +56 9 1234 5678'],
            'rut': ['RUT/NIT: 00.000.000-0', 'RUT: 12.345.678-9'],
            'mensaje_pie': ['¡Gracias por su compra!']
        }
        
        actualizado = False
        if config.nombre in valores_por_defecto['nombre']:
            config.nombre = ''
            actualizado = True
        if config.direccion in valores_por_defecto['direccion']:
            config.direccion = ''
            actualizado = True
        if config.fono in valores_por_defecto['fono']:
            config.fono = ''
            actualizado = True
        if config.rut in valores_por_defecto['rut']:
            config.rut = ''
            actualizado = True
        if config.mensaje_pie in valores_por_defecto['mensaje_pie']:
            config.mensaje_pie = ''
            actualizado = True
        
        if actualizado:
            config.save()
    
    if request.method == 'POST':
        config.nombre = request.POST.get('nombre', '').strip()
        config.rut = request.POST.get('rut', '').strip()
        config.direccion = request.POST.get('direccion', '').strip()
        config.fono = request.POST.get('fono', '').strip()
        config.correo = request.POST.get('correo', '').strip()
        config.sitio_web = request.POST.get('sitio_web', '').strip()
        config.mensaje_pie = request.POST.get('mensaje_pie', '').strip()
        
        # Manejar el logo si se sube uno nuevo
        if 'logo' in request.FILES:
            config.logo = request.FILES['logo']
        
        config.save()
        messages.success(request, 'Configuración de boleta guardada correctamente.')
        return redirect('configurar_boleta')
    
    return render(request, 'venta/configurar_boleta.html', {
        'config': config
    })


@require_POST
def eliminar_reembolso(request, id):
    """Elimina un reembolso y restaura el stock, cantidades y valores a la venta"""
    try:
        reembolso = get_object_or_404(Reembolso, id_reembolso=id)
        venta = reembolso.venta
        
        with transaction.atomic():
            # Restaurar cantidades y valores en los detalles de la venta
            for detalle_reembolso in reembolso.detalles.all():
                producto = detalle_reembolso.producto
                cantidad_reembolsada = detalle_reembolso.cantidad
                
                # Buscar el detalle de la venta correspondiente al producto
                detalle_venta = venta.detalles.filter(producto=producto).first()
                
                if detalle_venta:
                    # Restaurar la cantidad en el detalle de la venta
                    detalle_venta.cantidad += cantidad_reembolsada
                    # Recalcular el subtotal
                    detalle_venta.subtotal = detalle_venta.cantidad * detalle_venta.precio_unitario
                    detalle_venta.save()
                
                # Restar el stock que se había devuelto al crear el reembolso
                producto.stock_actual -= cantidad_reembolsada
                producto.save()
            
            # Eliminar el reembolso (esto también eliminará los detalles por CASCADE)
            reembolso.delete()
            
            # Actualizar el total de la venta
            venta.actualizar_total()
            
            # Actualizar el estado de los detalles de la venta
            for detalle_venta in venta.detalles.all():
                detalle_venta.actualizar_estado()
            
            # Actualizar el estado de la venta
            venta.actualizar_estado()
            venta.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Reembolso eliminado correctamente.',
            'reembolso_id': id,
            'venta_id': venta.id_venta,
            'venta_estado': venta.estado
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error al eliminar el reembolso: {str(e)}'
        })

def lista_reembolsos(request):
    """Vista para listar todos los reembolsos"""
    if not request.session.get('usuario_id'):
        return redirect('login')
    
    try:
        usuario = Usuario.objects.get(id_usuario=request.session.get('usuario_id'))
    except Usuario.DoesNotExist:
        messages.error(request, 'Usuario no encontrado.')
        return redirect('login')
    
    mostrar = int(request.GET.get('mostrar', 10))
    orden = request.GET.get('orden', 'desc')
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')
    search_query = request.GET.get('search', '').strip()
    filter_estados = request.GET.getlist('filter_estado')
    
    reembolsos_qs = Reembolso.objects.all()
    
    # Filtros de fecha
    if fecha_inicio:
        fecha_inicio_parsed = parse_date(fecha_inicio)
        if fecha_inicio_parsed:
            fecha_inicio_datetime = timezone.make_aware(datetime.combine(fecha_inicio_parsed, time.min))
            reembolsos_qs = reembolsos_qs.filter(fecha_hora__gte=fecha_inicio_datetime)
    if fecha_fin:
        fecha_fin_parsed = parse_date(fecha_fin)
        if fecha_fin_parsed:
            fecha_fin_datetime = timezone.make_aware(datetime.combine(fecha_fin_parsed, time.max))
            reembolsos_qs = reembolsos_qs.filter(fecha_hora__lte=fecha_fin_datetime)
    
    # Filtro por estados de la venta
    if filter_estados:
        reembolsos_qs = reembolsos_qs.filter(venta__estado__in=filter_estados)
    
    # Búsqueda por número de venta
    if search_query:
        # Intentar convertir a número para búsqueda exacta
        if search_query.isdigit():
            venta_num = int(search_query)
            reembolsos_qs = reembolsos_qs.filter(
                Q(venta__numero_venta=venta_num) | 
                Q(venta__id_venta=venta_num)
            )
        else:
            # Si contiene letras, buscar por coincidencias en número_venta convertido a string
            from django.db.models import CharField
            from django.db.models.functions import Cast
            reembolsos_qs = reembolsos_qs.annotate(
                numero_venta_str=Cast('venta__numero_venta', CharField()),
                id_venta_str=Cast('venta__id_venta', CharField())
            ).filter(
                Q(numero_venta_str__icontains=search_query) |
                Q(id_venta_str__icontains=search_query)
            )
    
    # Ordenamiento
    if orden == 'asc':
        reembolsos_qs = reembolsos_qs.order_by('fecha_hora', 'id_reembolso')
    else:
        reembolsos_qs = reembolsos_qs.order_by('-fecha_hora', '-id_reembolso')
    
    # Paginación
    paginator = Paginator(reembolsos_qs, mostrar)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Contar filtros activos
    filter_count = 0
    if fecha_inicio:
        filter_count += 1
    if fecha_fin:
        filter_count += 1
    if filter_estados:
        filter_count += len(filter_estados)
    if search_query:
        filter_count += 1
    
    # Calcular total de reembolsos
    total_reembolsos = reembolsos_qs.aggregate(total=models.Sum('total_devuelto'))['total'] or 0
    
    context = {
        'reembolsos': page_obj,
        'page_obj': page_obj,
        'mostrar': mostrar,
        'orden': orden,
        'fecha_inicio': fecha_inicio,
        'fecha_fin': fecha_fin,
        'search_query': search_query,
        'filter_estados': filter_estados,
        'filter_count': filter_count,
        'total_reembolsos': total_reembolsos,
    }
    
    # Si es una petición AJAX, devolver solo el contenido de la tabla
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return render(request, 'venta/partials/table_content_reembolsos.html', context)
    
    return render(request, 'venta/lista_reembolsos.html', context)


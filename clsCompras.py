import re
import time
from datetime import datetime
from datetime import timedelta
from pywinauto import Desktop
from pywinauto.keyboard import send_keys
from clsCambioPeriodo import clsCambioPeriodo
from log import log

class clsCompras(clsCambioPeriodo):
    def __init__(self):
        super().__init__()

    ##################################################################################
    #   VALIDANDO SALDO
    ##################################################################################
    def fnValidarSaldo(self, winADR, objOS):
        try:
            self.fnModuloCompras(winADR)
            hoy = datetime.today()
            wFechaDesde = (hoy.replace(day=1) - timedelta(days=1)).replace(day=1).strftime("%d/%m/%Y")
            wFechaHasta = hoy.strftime("%d/%m/%Y")

            winADR_uia, _ = self.fnValidarNisiraAbiertoCompras(wFechaDesde, wFechaHasta)
            filtroAplicado = self.fnBuscarOrdenServicio(winADR_uia, objOS["OS"])
            if not filtroAplicado:
                log.info("No se pudo aplicar el filtro")
                return False

            ventanaAbierta = False
            log.info(f"Abriendo orden de servicio {objOS['OS']}")
            for intento in range(1, 4):
                winADR_uia.type_keys("^~")
                try:
                    winOrden = winADR_uia.child_window(title="Edición de Orden de Servicios - edt_ordenservicios", control_type="Window").wrapper_object()
                    if bool(winOrden.is_visible()) and winOrden.is_enabled():
                        log.info("La ventana está visible y habilitada")
                    winOrden.set_focus()
                    ventanaAbierta = True
                    break
                except Exception:
                    log.error(f"Intento {intento}/3 para abrir {objOS['OS']}")
                finally:
                    time.sleep(1)

            if ventanaAbierta:
                try:
                    winOrden = self.fnMaximizarVentana(winOrden)
                    log.info(f"Se abrió la ventana de orden de servicio {objOS['OS']}")
                    log.info(f"Obteniendo los detalles de la fila {objOS['OS']}")
                    objFilasDet = self.fnRetornarFilasDetalle(winOrden)
                    pChrItem = objFilasDet[-1][0]
                    time.sleep(5)

                    controlEstado = self.fnObtenerEstadoDocumento(winOrden)
                    if not controlEstado.is_visible() or not controlEstado.is_enabled():
                        raise Exception("El campo Estado no está disponible.")

                    r = controlEstado.rectangle()
                    controlEstado.click_input(coords=(r.width() // 2, r.height() // 2))
                    time.sleep(2)

                    winSeguimiento = winADR_uia.child_window(title_re=r".*Seguimiento de la Orden de Servicio.*", control_type="Window")
                    winSeguimiento.wait("exists visible enabled ready", timeout=50)
                    winSeguimiento.set_focus()

                    wSaldoNisira = float(self.fnRetornarSaldo(winSeguimiento, "Saldo") or 0)
                    wMontoUsado = float(self.fnRetornarSaldo(winSeguimiento, "Total O/Serv.") or 0)
                    wMontoImportar = float(objOS["total"] or 0)
                    pMontoTotal = wSaldoNisira + wMontoUsado

                    log.info(f"OS: {objOS['OS']} | Total: {pMontoTotal} | Usado: {wMontoUsado} | Saldo: {wSaldoNisira} | Importar: {wMontoImportar}")
                    self.fnActualizarSaldoOS(objOS["OS"], pChrItem, pMontoTotal, wSaldoNisira, objOS["PLANTA"], objOS["CULTIVO"])

                    log.info("Se esta asignando un monto de 20000 para pruebas de importación...")

                    if wSaldoNisira >= wMontoImportar and wSaldoNisira >= float(objOS["SALDO_USUARIO"]):
                        log.info(f"Saldo de la orden de servicio {objOS['OS']}: {wSaldoNisira} se puede seguir importando")
                        return True
                    else:
                        pAsunto = "MONITOREO NISIRA - SALDO INSUFICIENTE"
                        pMensaje = f"La Orden de Servicio {objOS['OS']} tiene un Saldo disponible {wSaldoNisira} y el Monto a importar {wMontoImportar}"
                        pAccionRequerida = "Aumentar el saldo o crear otra Orden de Servicio"
                        self.fnEnviarCorreoSkyros(pAsunto, pMensaje, pAccionRequerida)
                        return False
                except Exception as e:
                    log.error(e)
                    return False
            else:
                log.info("Ventana no esta abierta")
                return False
        except Exception as e:
            log.error(e)
            return False
        finally:
            log.info("Saldo consultado")
            self.fnCerrarEdicionOrdenServicio()

    def fnValidarSaldoFinal(self, winADR, objOS):
        try:
            self.fnModuloCompras(winADR)
            hoy = datetime.today()
            wFechaDesde = (hoy.replace(day=1) - timedelta(days=1)).replace(day=1).strftime("%d/%m/%Y")
            wFechaHasta = hoy.strftime("%d/%m/%Y")

            winADR_uia, _ = self.fnValidarNisiraAbiertoCompras(wFechaDesde, wFechaHasta)
            filtroAplicado = self.fnBuscarOrdenServicio(winADR_uia, objOS["OS"])
            if not filtroAplicado:
                log.info("No se pudo aplicar el filtro")
                return False

            ventanaAbierta = False
            log.info(f"Abriendo orden de servicio {objOS['OS']}")
            for intento in range(1, 4):
                winADR_uia.type_keys("^~")
                try:
                    winOrden = winADR_uia.child_window(title="Edición de Orden de Servicios - edt_ordenservicios", control_type="Window").wrapper_object()
                    if bool(winOrden.is_visible()) and winOrden.is_enabled():
                        log.info("La ventana está visible y habilitada")
                    winOrden.set_focus()
                    ventanaAbierta = True
                    break
                except Exception:
                    log.error(f"Intento {intento}/3 para abrir {objOS['OS']}")
                finally:
                    time.sleep(1)

            if ventanaAbierta:
                try:
                    winOrden = self.fnMaximizarVentana(winOrden)
                    log.info(f"Se abrió la ventana de orden de servicio {objOS['OS']}")
                    log.info(f"Obteniendo los detalles de la fila {objOS['OS']}")
                    objFilasDet = self.fnRetornarFilasDetalle(winOrden)
                    pChrItem = objFilasDet[-1][0]
                    time.sleep(1)

                    controlEstado = self.fnObtenerEstadoDocumento(winOrden)
                    if not controlEstado.is_visible() or not controlEstado.is_enabled():
                        raise Exception("El campo Estado no está disponible.")

                    r = controlEstado.rectangle()
                    controlEstado.click_input(coords=(r.width() // 2, r.height() // 2))
                    time.sleep(2)

                    winSeguimiento = winADR_uia.child_window(title_re=r".*Seguimiento de la Orden de Servicio.*", control_type="Window")
                    winSeguimiento.wait("exists visible enabled ready", timeout=50)
                    winSeguimiento.set_focus()

                    wSaldoNisira = float(self.fnRetornarSaldo(winSeguimiento, "Saldo") or 0)
                    wMontoUsado = float(self.fnRetornarSaldo(winSeguimiento, "Total O/Serv.") or 0)
                    pMontoTotal = wSaldoNisira + wMontoUsado

                    log.info(f"OS: {objOS['OS']} | Total: {pMontoTotal} | Usado: {wMontoUsado} | Saldo: {wSaldoNisira} ")
                    self.fnActualizarSaldoOS(objOS["OS"], pChrItem, pMontoTotal, wSaldoNisira, objOS["PLANTA"], objOS["CULTIVO"])
                    return True
                except Exception as e:
                    log.error(e)
                    return False
            else:
                log.info("Ventana no esta abierta")
                return False
        except Exception as e:
            log.error(e)
            return False
        finally:
            log.info("Saldo consultado")
            self.fnCerrarEdicionOrdenServicio()

    ##################################################################################
    #   HELPERS
    ##################################################################################
    def fnPrepararOrdenServicio(self, winPackingUIA, pFechaDesde, pFechaHasta):
        winPackingUIA.wait("visible", timeout=10)
        winPackingUIA.set_focus()

        edits = winPackingUIA.descendants(control_type="Edit")
        edits_fecha = [e for e in edits if e.is_enabled() and e.rectangle().top < 220]

        if len(edits_fecha) < 2:
            raise Exception("No se encontraron campos de fecha")

        txtDesde = edits_fecha[-2]
        txtHasta = edits_fecha[-1]
        btnActualizar = winPackingUIA.child_window(title="Actualizar", control_type="Button")
        self.fnActualizarFecha(txtDesde, pFechaDesde)
        self.fnActualizarFecha(txtHasta, pFechaHasta)
        self.fnValidar(btnActualizar, "click")
        time.sleep(2)

    def fnCerrarOrdenesServicioDuplicados(self):
        try:
            winADR_uia = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO*")
            ventanas = winADR_uia.children(title_re=r"^Órdenes de Servicio.*", control_type="Window")

            if len(ventanas) > 1:
                log.info(f"Hay {len(ventanas)} Órdenes de Servicio abiertas. Cerrando todas...")
                for w in ventanas:
                    try:
                        w.set_focus()
                        send_keys("^{F4}")
                        time.sleep(1)
                    except Exception:
                        pass
                return True
        except Exception as e:
            log.info("Error cerrando Órdenes de Servicio duplicados: " + str(e))
        return False

    def fnCerrarEdicionOrdenServicio(self):
        try:
            winADR_uia = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO*")

            while True:
                winSeguimiento = winADR_uia.child_window(title_re=r".*Seguimiento de la Orden de Servicio.*", control_type="Window")
                if not winSeguimiento.exists(timeout=2):
                    log.info("Se cerró Seguimiento de la Orden de Servicio")
                    break
                log.info("Cerrando ventana Seguimiento de la Orden de Servicio pendiente...")
                winSeguimiento.click_input()
                send_keys("^{F4}")
                time.sleep(1)

            while True:
                winEdit = winADR_uia.child_window(title_re=r"^Edición\s+de\s+Orden de Servicios.*", control_type="Window")
                if not winEdit.exists(timeout=2):
                    log.info("Se cerró Edición de la Orden de Servicio")
                    break
                log.info("Cerrando ventana Edición Orden de Servicios pendiente...")
                winEdit.click_input()
                send_keys("^{F4}")
                time.sleep(1)

            while True:
                winOrden = winADR_uia.child_window(title_re=r"^[ÓO]rdenes de Servicio.*", control_type="Window")
                if not winOrden.exists(timeout=2):
                    log.info("Se cerró Órdenes de Servicio")
                    break
                log.info("Cerrando ventana Órdenes de Servicio pendiente...")
                winOrden.click_input()
                send_keys("^{F4}")
                time.sleep(1)

            return True
        except Exception as e:
            log.error("Error cerrando ventanas de Orden de Servicio: " + str(e))
            return False

    def fnModuloCompras(self, winADR):
        winADR_uia = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO*")
        try:
            winPackingUIA = winADR_uia.child_window(title_re=r"^Órdenes de Servicio.*", control_type="Window")
            if winPackingUIA.exists(timeout=10):
                winPackingUIA.set_focus()
                log.info("Packing List ya está abierto.")
                return winPackingUIA
        except Exception:
            pass

        log.info("Abriendo Modulo")
        while True:
            try:
                winADR.set_focus()
                winADR.type_keys("%M")
                time.sleep(1)

                log.info("Seleccionando Modulos -> Compras")
                winADR.type_keys("{HOME}")
                self.fnValidar(winADR, "enter")
                time.sleep(1)

                winUIA = Desktop(backend="uia").window(handle=winADR.handle)
                if not winUIA.child_window(title="COMPRAS", control_type="Button").exists(timeout=5):
                    raise Exception("No se seleccionó correctamente el módulo COMPRAS")
                break
            except Exception as e:
                log.error("ERROR módulo: " + str(e))
                if self.fnValidarErrorCriticoNisira():
                    raise Exception("Nisira cerrado por error crítico")

                winADR = self.fnObtenerWinNisira()
                if winADR is None:
                    winADR = self.fnAbrirAplication()
                time.sleep(1)

        log.info("Abriendo Movimientos")
        while True:
            try:
                winADR.set_focus()
                send_keys("%")
                send_keys("{RIGHT 2}")
                self.fnValidar(winADR, "enter")
                time.sleep(1)

                log.info("Seleccionando Movimientos -> Ordenes de Servicio")
                winADR.type_keys("{DOWN 7}")
                self.fnValidar(winADR, "enter")
                time.sleep(1)

                winModuloUIA = winADR_uia.child_window(title_re=r"^Órdenes de Servicio.*", control_type="Window")
                winModuloUIA.wait("visible", timeout=10)
                winModuloUIA.set_focus()
                return winModuloUIA
            except Exception as e:
                log.error("ERROR Órdenes de Servicio: " + str(e))
                if self.fnCerrarOrdenesServicioDuplicados():
                    time.sleep(2)
                    continue
                time.sleep(1)

    def fnValidarNisiraAbiertoCompras(self, pFechaDesde, pFechaHasta):
        try:
            winADR_uia = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO*")
            if not winADR_uia.exists(timeout=10):
                raise Exception("Nisira no está abierto")

            winPackingUIA = winADR_uia.child_window(title_re=r"^Packing List.*", control_type="Window")
            if not winPackingUIA.exists(timeout=10):
                raise Exception("Packing List no está abierto")
            self.fnPrepararOrdenServicio(winPackingUIA, pFechaDesde, pFechaHasta)
            return winADR_uia, winPackingUIA

        except Exception as e:
            log.error("Nisira cerrado o Packing List no disponible. Reabriendo...")
            log.error("Detalle: " + str(e))
            winADR = self.fnAbrirAplication()
            winPackingUIA = self.fnModuloCompras(winADR)

            winADR_uia = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO*")
            self.fnPrepararOrdenServicio(winPackingUIA, pFechaDesde, pFechaHasta)
            return winADR_uia, winPackingUIA

    def fnBuscarOrdenServicio(self, winADR_uia, pOrdenServicio):
        try:
            if not pOrdenServicio:
                raise Exception("El número de orden de servicio está vacío.")

            intentos = 0
            while intentos < 5:
                try:
                    winADR_uia.set_focus()
                    send_keys("^s")
                    time.sleep(1)

                    panelNisira = next(control for control in winADR_uia.children() if control.element_info.control_type == "Pane" and "nisira" in control.element_info.name.lower())
                    winFiltro = next(control for control in panelNisira.children() if control.element_info.name == "Buscar" and control.element_info.control_type == "Window")
                    if winFiltro.is_visible():
                        log.info("Buscador visible.")
                        break
                    intentos += 1
                except Exception:
                    pass

            if intentos == 5:
                raise Exception("No se pudo visualizar el buscador.")

            winADR_uia.set_focus()
            send_keys("{TAB 4}")
            send_keys("^a{DEL}")
            send_keys(str(pOrdenServicio), with_spaces=True)
            send_keys("{ENTER}")
            time.sleep(1)

            winADR_uia.set_focus()
            send_keys("%b")
            time.sleep(1)

            winADR_uia.set_focus()
            send_keys("%a")
            time.sleep(1)

            log.info(f"Filtro aplicado para orden de servicio: {pOrdenServicio}")
            return True
        except Exception as ex:
            log.error("ERROR fnBuscarOrdenServicio: " + str(ex))
            try:
                send_keys("{ESC}")
            except Exception:
                pass
            return False

    def fnObtenerEstadoDocumento(self, winOrden):
        try:
            rectOrden = winOrden.rectangle()
            controles = [
                c
                for c in winOrden.descendants(control_type="Edit")
                if (
                    c.element_info.name == "H"
                    and c.rectangle().left > rectOrden.left + (rectOrden.width() * 0.65)
                    and c.rectangle().top < rectOrden.top + (rectOrden.height() * 0.15)
                    and c.rectangle().width() > 100
                )
            ]

            if not controles:
                raise Exception("No se encontró el campo Estado.")
            return min(controles, key=lambda c: (c.rectangle().top, -c.rectangle().left))
        except Exception as e:
            raise Exception("Error obteniendo el campo Estado: " + str(e))

    def fnRetornarSaldo(self, winSeguimiento, pTexto):
        try:
            controles = winSeguimiento.descendants()
            labelSaldo = next(ctrl for ctrl in controles if (ctrl.element_info.control_type in ("Text", "Static") and ctrl.window_text().strip() == pTexto))
            rectSaldo = labelSaldo.rectangle()
            candidatos = []

            for ctrl in controles:
                try:
                    if ctrl.element_info.control_type != "Edit":
                        continue
                    rectEdit = ctrl.rectangle()
                    if rectEdit.left >= rectSaldo.right and abs(rectEdit.mid_point().y - rectSaldo.mid_point().y) <= 10:
                        distancia = rectEdit.left - rectSaldo.right
                        candidatos.append((distancia, ctrl))
                except Exception:
                    pass

            if not candidatos:
                raise Exception("No se encontró el campo asociado a Saldo.")

            campoSaldo = min(candidatos, key=lambda x: x[0])[1]
            try:
                valor = campoSaldo.get_value()
            except Exception:
                try:
                    valor = campoSaldo.iface_value.CurrentValue
                except Exception:
                    valor = campoSaldo.window_text()
            return str(valor or "").strip()
        except Exception as e:
            log.error("Error obteniendo saldo: " + type(e).__name__ + " - " + str(e))
            return ""

    def fnRetornarFilasDetalle(self, winOrden):
        try:
            for intento in range(1, 4):
                try:
                    log.info(f"Intento {intento}/3 obteniendo detalle de la OS")
                    filasGrid = [c for c in winOrden.descendants(control_type="Custom") if (c.element_info.name.isdigit() and c.rectangle().width() > winOrden.rectangle().width() * 0.80)]
                    if not filasGrid:
                        raise Exception("No se encontraron filas de detalle.")

                    filasGrid.sort(key=lambda c: c.rectangle().top)
                    edits = winOrden.descendants(control_type="Edit")
                    tieneData = any(str(ctrl.iface_value.CurrentValue or "").strip() for ctrl in edits if filasGrid[0].rectangle().top <= ctrl.rectangle().top <= filasGrid[-1].rectangle().bottom)
                    if not tieneData:
                        filasGrid[0].click_input()
                        send_keys("{F2}")
                        time.sleep(1)
                        edits = winOrden.descendants(control_type="Edit")

                    resultado = []
                    for fila in filasGrid:
                        rFila = fila.rectangle()
                        valores = []

                        for ctrl in edits:
                            try:
                                r = ctrl.rectangle()
                                if abs(r.top - rFila.top) <= 3 and abs(r.bottom - rFila.bottom) <= 3 and r.left >= rFila.left and r.right <= rFila.right:
                                    valor = str(ctrl.iface_value.CurrentValue or "").strip()
                                    valores.append((r.left, valor))
                            except Exception:
                                pass

                        valores.sort(key=lambda x: x[0])
                        valores = [x[1] for x in valores]
                        if valores and re.fullmatch(r"\d{3}", valores[0]):
                            resultado.append(valores)

                    if resultado:
                        return resultado
                    raise Exception("La grilla existe pero todavía no expone información.")
                except Exception as e:
                    log.warning(f"Intento {intento}/3 falló: {str(e)}")
                    winOrden.set_focus()
                    time.sleep(1)
            raise Exception("No se pudo obtener el detalle después de 3 intentos.")
        except Exception as e:
            log.error("Error obteniendo detalle: " + str(e))
            return []

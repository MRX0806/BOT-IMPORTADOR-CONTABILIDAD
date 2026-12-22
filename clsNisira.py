import re
import time
import win32gui
from pywinauto import Desktop
from pywinauto.keyboard import send_keys
from clsConfig import clsConfig
from pywinauto import Application, Desktop
from pywinauto.keyboard import send_keys
from pywinauto.timings import wait_until
from log import log

class clsNisira(clsConfig):
    def __init__(self):
        super().__init__()

    # ============================================================
    # NISIRA
    # ============================================================
    def fnObtenerWinNisira(self):
        ventanas = Desktop(backend="win32").windows(title_re=r".*nisira.*DON RICARDO*")
        if len(ventanas) == 0:
            return None

        principal = None
        for w in ventanas:
            try:
                if w.is_visible() and w.is_enabled():
                    principal = w
                    break
            except Exception:
                pass

        if principal is None:
            principal = ventanas[0]

        for w in ventanas:
            try:
                if w.handle != principal.handle:
                    log.info("Cerrando ventana duplicada de Nisira...")
                    w.close()
                    time.sleep(1)
            except Exception:
                pass
        return principal

    def fnAbrirAplication(self):
        log.info("Abriendo Nisira")

        while True:
            try:
                winADR = self.fnObtenerWinNisira()
                if winADR is not None:
                    try:
                        winADR.set_focus()
                    except Exception:
                        pass
                    log.info("Nisira ya está logueado.")
                    return winADR

                ventana = Desktop(backend="uia").window(title_re=r".*NISIRA ERP.*")
                if ventana.exists(timeout=3):
                    log.info("Nisira ya está abierto en Login. Se ingresarán las credenciales.")
                    try:
                        ventana.set_focus()
                    except Exception:
                        pass
                else:
                    log.info("Nisira no está abierto. Iniciando aplicación...")
                    Application(backend="win32").start(cmd_line=self.wRuta, work_dir=self.dir)
                    time.sleep(3)
                    ventana = Desktop(backend="uia").window(title_re=r".*NISIRA ERP.*")
                    ventana.wait("exists visible", timeout=30)

                #cbobdatos = ventana.child_window(title="cbobdatos", control_type="ComboBox")
                #cbobdatos.set_focus()
                #cbobdatos.type_keys("{DOWN 3}")
                #self.fnValidar(cbobdatos, "enter")
                #time.sleep(1)

                login = ventana.child_window(title="Ingreso - password", control_type="Window")
                if not login.exists(timeout=10):
                    winADR = self.fnObtenerWinNisira()
                    if winADR is not None:
                        return winADR
                    raise Exception("No se encontró la ventana de login.")

                usuario = login.child_window(control_type="Edit", found_index=1)
                password = login.child_window(control_type="Edit", found_index=0)
                btn_aceptar = login.child_window(title=" Aceptar", control_type="Button")

                log.info("Ingresando usuario y contraseña")
                self.fnValidar(usuario, "click")
                self.fnValidarCampo(usuario, self.wUsuario)

                self.fnValidar(password, "click")
                self.fnValidarCampo(password, self.wClave)

                btn_aceptar.set_focus()
                send_keys("{SPACE}")
                time.sleep(2)

                winADR = self.fnObtenerWinNisira()
                if winADR is None:
                    raise Exception("Nisira se cerró o no inició después del login.")
                try:
                    winADR.set_focus()
                except Exception:
                    pass
                log.info("Ingreso correctamente")
                return winADR

            except Exception as e:
                log.error("ERROR fnAbrirAplication: " + str(e))
                try:
                    winADR = self.fnObtenerWinNisira()
                    if winADR is not None:
                        log.info("Nisira ya se encuentra logueado.")
                        return winADR
                except Exception:
                    pass

                try:
                    ventana = Desktop(backend="uia").window(title_re=r".*NISIRA ERP.*")
                    if ventana.exists(timeout=3):
                        log.warning("Nisira sigue abierto en Login. No se abrirá otra instancia.")
                        time.sleep(2)
                        continue
                except Exception:
                    pass
                log.warning("Nisira no está abierto. Se volverá a intentar.")
                time.sleep(2)

    def fnValidarErrorCriticoNisira(self):
        try:
            winADR = self.fnObtenerWinNisira()
            if winADR is not None:
                pidNisira = winADR.process_id()
            else:
                ventana = Desktop(backend="uia").window(title_re=".*NISIRA ERP.*")
                ventana.wait("visible", timeout=30)
                ventanaLogin = ventana.child_window(title="Ingreso - password", control_type="Window")
                if not ventanaLogin.exists(timeout=10):
                    return False
                pidNisira = ventanaLogin.process_id()

            for w in Desktop(backend="uia").windows():
                try:
                    if w.process_id() != pidNisira:
                        continue
                    titulo = w.window_text().lower()

                    if "packing list" in titulo or "edición packing list" in titulo or "edicion packing list" in titulo or titulo == "nisira erp" or titulo == "ingreso - password":
                        continue

                    texto = " ".join([c.window_text() for c in w.descendants() if c.window_text().strip()]).lower()
                    textoCompleto = titulo + " " + texto
                    esErrorCritico = (
                        "mensaje del sistema" in textoCompleto
                        or "error del sistema" in textoCompleto
                        or "control de licencias" in textoCompleto
                        or "control de asistencia" in textoCompleto
                        or "sqlstate" in textoCompleto
                        or "no se encuentra el alias" in textoCompleto
                        or "desenlazando objeto" in textoCompleto
                        or "expiró el tiempo de espera" in textoCompleto
                        or "expiro el tiempo de espera" in textoCompleto
                        or "error de conexión" in textoCompleto
                        or "error de conexion" in textoCompleto
                        or "error" in textoCompleto
                        or "inicio de sesión en microsoft sql server" in textoCompleto
                    )

                    if esErrorCritico:
                        log.error("Diálogo crítico de Nisira detectado: " + w.window_text())
                        try:
                            btn = w.child_window(title_re=".*Aceptar.*|.*OK.*|.*Sí.*|.*Yes.*", control_type="Button")
                            btn.click_input()
                        except Exception:
                            try:
                                w.set_focus()
                                send_keys("{ENTER}")
                            except Exception:
                                pass
                        time.sleep(1)
                        self.fnCerrarNisiraForzado()
                        return True
                except Exception:
                    pass
        except Exception as e:
            log.error("Error validando diálogo crítico Nisira: " + str(e))
        return False

    def fnCerrarNisiraForzado(self):
        try:
            ventanas = Desktop(backend="win32").windows(title_re=r".*nisira.*DON RICARDO*")
            for w in ventanas:
                try:
                    log.info("Cerrando Nisira...")
                    app = Application(backend="win32").connect(handle=w.handle)
                    app.kill()
                    time.sleep(2)
                except Exception as e:
                    log.error("No se pudo cerrar una ventana Nisira: " + str(e))
        except Exception as e:
            log.error("Error cerrando Nisira: " + str(e))

    def fnValidarNisiraAbierto(self):
        try:
            winADR_uia = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO*")
            if not winADR_uia.exists(timeout=10):
                raise Exception("Nisira no está abierto")

            winModuloUIA = winADR_uia.child_window(title_re=r"^Importar Movimientos.*", control_type="Window")
            if not winModuloUIA.exists(timeout=10):
                raise Exception("Importar Movimientos no está abierto")
            return winADR_uia, winModuloUIA

        except Exception as e:
            log.info("Nisira cerrado o Packing List no disponible. Reabriendo...")
            log.info("Detalle: " + str(e))
            winADR = self.fnAbrirAplication()
            winModuloUIA = self.fnModulos(winADR)

            winADR_uia = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO*")
            return winADR_uia, winModuloUIA

    # ============================================================
    # MENSAJES NISIRA
    # ============================================================
    def fnAceptarMensajeSistema(self, winADR_uia, timeout=15):
        inicio = time.time()
        try:
            while time.time() - inicio < timeout:
                try:
                    winMensaje = next(c for c in winADR_uia.descendants() if c.window_text() == "Mensaje del Sistema")
                    next(c for c in winMensaje.descendants() if c.window_text() == "Aceptar").click_input()
                    return
                except Exception:
                    time.sleep(0.5)
        except Exception:
            log.warning("No apareció el mensaje del sistema.")

    def fnConfirmarMensajeSistema(self, winADR_uia, timeout=30):
        inicio = time.time()
        while time.time() - inicio < timeout:
            try:
                winMensaje = next(c for c in winADR_uia.descendants() if c.window_text() == "Mensaje del Sistema")
                next(c for c in winMensaje.descendants() if c.window_text().strip() in ("Sí", "Si")).click_input()
                return
            except Exception:
                time.sleep(0.5)
        raise Exception("No apareció el mensaje de confirmación.")

    def fnClickBoton(self, boton, winADR_uia, textoEsperado="Mensaje del Sistema", timeout=20):
        inicio = time.time()
        try:
            while time.time() - inicio < timeout:
                try:
                    if not boton.is_enabled():
                        time.sleep(0.5)
                        continue

                    ventana = boton.top_level_parent()
                    if not ventana.is_active():
                        time.sleep(0.5)
                        continue

                    boton.set_focus()
                    time.sleep(0.2)
                    boton.click_input()
                    time.sleep(0.7)

                    try:
                        next(c for c in winADR_uia.descendants() if c.window_text() == textoEsperado)
                        return True
                    except StopIteration:
                        time.sleep(0.5)
                except Exception:
                    time.sleep(0.5)
        except Exception:
            log.warning(f"No se pudo ejecutar correctamente el botón: {boton.window_text()}")
        return False
    
    # ============================================================
    # MODULO IMPORTADOR
    # ============================================================
    def fnModulos(self, winADR):
        winADR_uia = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO*")
        try:
            winModuloUIA = winADR_uia.child_window(title_re=r"^Importar Movimientos.*", control_type="Window")
            if winModuloUIA.exists(timeout=10):
                winModuloUIA.set_focus()
                log.info("Importar Movimientos de los Modulos ya está abierto.")
                return winModuloUIA
        except Exception:
            pass

        log.info("Abriendo Modulo")
        while True:
            try:
                winADR.set_focus()
                winADR.type_keys("%M")
                time.sleep(2)

                log.info("Seleccionando Modulos -> Por Pagar")
                winADR.type_keys("{DOWN 4}")
                self.fnValidar(winADR, "enter")
                time.sleep(1)

                winUIA = Desktop(backend="uia").window(handle=winADR.handle)
                if not winUIA.child_window(title="PORPAGAR", control_type="Button").exists(timeout=5):
                    raise Exception("No se seleccionó correctamente el módulo PORPAGAR")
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
                send_keys("{RIGHT 6}")
                self.fnValidar(winADR, "enter")
                time.sleep(1)

                send_keys("{DOWN 6}")
                time.sleep(1)
                send_keys("{RIGHT}")
                time.sleep(1)

                send_keys("{DOWN 11}")
                time.sleep(0.5)
                self.fnValidar(winADR, "enter")

                winModuloUIA = winADR_uia.child_window(title_re=r"^Importar Movimientos.*", control_type="Window")
                winModuloUIA.wait("visible", timeout=10)
                winModuloUIA.set_focus()
                return winModuloUIA
            except Exception as e:
                log.error("ERROR Importar Movimientos: " + str(e))
                time.sleep(1)

    def fnCerrarImportarMovimientos(self):
        try:
            winADR_uia = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO*")
            winADR_uia.exists(timeout=10)

            winModuloUIA = winADR_uia.child_window(title_re=r"^Importar Movimientos.*", control_type="Window")
            if winModuloUIA.exists(timeout=3):
                winModuloUIA.set_focus()
                winModuloUIA.type_keys("^{F4}")
                winModuloUIA.wait_not("exists", timeout=5)
                log.info("Ventana Importar Movimientos cerrada correctamente.")
                return True

            log.warning("La ventana Importar Movimientos no está abierta.")
            return False
        except Exception:
            log.exception("Error al cerrar la ventana Importar Movimientos.")
            return False

    # ============================================================
    # MODULO PROVISIONES DE DOCUMENTOS POR PAGAR
    # ============================================================
    def fnModuloProvisionesDocumentosPagar(self, winADR):
        winADR_uia = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO*")
        try:
            winModuloUIA = winADR_uia.child_window(title_re=r"^Provisiones de Documentos por Pagar.*", control_type="Window")
            if winModuloUIA.exists(timeout=10):
                winModuloUIA.set_focus()
                log.info("Provisiones de Documentos por Pagar de los Modulos ya está abierto.")
                return winModuloUIA
        except Exception:
            pass

        log.info("Abriendo Modulo")
        while True:
            try:
                winADR.set_focus()
                winADR.type_keys("%M")
                time.sleep(2)

                log.info("Seleccionando Modulos -> Por Pagar")
                winADR.type_keys("{DOWN 4}")
                self.fnValidar(winADR, "enter")
                time.sleep(1)

                winUIA = Desktop(backend="uia").window(handle=winADR.handle)
                if not winUIA.child_window(title="PORPAGAR", control_type="Button").exists(timeout=5):
                    raise Exception("No se seleccionó correctamente el módulo PORPAGAR")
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

                send_keys("{HOME}")
                self.fnValidar(winADR, "enter")

                winModuloUIA = winADR_uia.child_window(title_re=r"^Provisiones de Documentos por Pagar.*", control_type="Window")
                winModuloUIA.wait("visible", timeout=10)
                winModuloUIA.set_focus()
                return winModuloUIA
            except Exception as e:
                log.error("ERROR Provisiones de Documentos por Pagar: " + str(e))
                time.sleep(1)

    def fnBuscarSiExisteDocumento(self, winProxPagar, objCantXlsx):
        log.info("Buscando registro importado")
        arrDocumentos = {"SOLICITUD": []}

        for pDocumento, pIdSolicitud in zip(objCantXlsx["DOCUMENTO"], objCantXlsx["SOLICITUD"]):
            log.info(f"Buscando el documento {pDocumento}")
            if self.fnBuscarDocumento(winProxPagar, pDocumento):
                grid = winProxPagar.child_window(title="O_grid1", control_type="Table")
                grid.wait("visible", timeout=5)
                grid.set_focus()

                objFilas = [fila for fila in grid.descendants(control_type="Custom") if fila.window_text().isdigit()]
                objFilas = self.fnRetornarFilas(objFilas)

                if not objFilas:
                    log.info(f"No se encontró el Documento {pDocumento} en Nisira.")
                else:
                    arrDocumentos["SOLICITUD"].append(pIdSolicitud)
            else:
                log.warning("Ocurrio un error...")

        if arrDocumentos['SOLICITUD']:
            self.fnActualizarEstadoImportador(2, arrDocumentos, "F")
            return True
        return False

    def fnBuscarDocumento(self, winProxPagar, pDocumento):
        try:
            if not pDocumento:
                raise Exception("El número de orden de servicio está vacío.")

            for intento in range(5):
                try:
                    winProxPagar.set_focus()
                    send_keys("^f")
                    time.sleep(2)

                    winADR_uia = Desktop(backend="uia").window(title_re=".*nisira AGRICOLA DON RICARDO S.A.C.*")
                    winFiltro = winADR_uia.child_window(title="Aplicar Filtro - filtro", control_type="Window")
                    if winFiltro.wait("exists visible enabled ready", timeout=5):
                        winFiltro.set_focus()
                        break

                    log.warning(f"No se abrió el filtro. Intento {intento + 1}/5")
                except Exception as e:
                    log.warning(f"Error buscando el filtro: {e}")

            comboCampo = winFiltro.child_window(title="cbo_Campo", control_type="ComboBox")
            campoValor = winFiltro.child_window(control_type="Edit", found_index=0)
            botonAgregar = winFiltro.child_window(title="Cmd_Where", control_type="Button")
            botonAceptar = winFiltro.child_window(title="Aceptar", control_type="Button")

            self.fnSeleccionarIDDocumentoSeguro(comboCampo)

            while True:
                winFiltro.set_focus()
                campoValor.click_input()
                campoValor.type_keys("^a{BACKSPACE}")
                time.sleep(0.5)

                campoValor.type_keys(str(pDocumento), with_spaces=True)
                time.sleep(0.3)

                valorActual = campoValor.get_value().strip()
                if valorActual == pDocumento:
                    log.info(f"Valor ingresado: {valorActual}")
                    break

            botonAgregar.click_input()
            time.sleep(0.5)

            botonAceptar.click_input()
            time.sleep(1)
            log.info(f"Filtro aplicado para el Documento: {pDocumento}")
            return True
        except Exception as ex:
            log.error("ERROR fnBuscarSiExisteDocumento: " + str(ex))
            try:
                send_keys("{ESC}")
            except Exception:
                pass
            return False

    def fnSeleccionarIDDocumentoSeguro(self, comboCampo, maxIntentos=3):
        campoEsperado = "IDDOCUMENTO"
        for intento in range(1, maxIntentos + 1):
            comboCampo.set_focus()
            comboCampo.click_input()
            send_keys("%{DOWN}")
            time.sleep(0.5)
            send_keys("{HOME}")
            time.sleep(0.2)
            for _ in range(14):
                send_keys("{DOWN}")
                time.sleep(0.1)

            send_keys("{ENTER}")
            time.sleep(0.5)
            comboCampo.click_input()
            time.sleep(0.5)
            send_keys("{ENTER}")
            time.sleep(0.5)

            campoSeleccionado = str(self.fnObtenerValorCombo(comboCampo) or "").strip().upper()
            if campoSeleccionado == campoEsperado:
                log.info("Campo IDDOCUMENTO seleccionado correctamente.")
                return True
            log.info(f"Intento {intento}: se seleccionó '{campoSeleccionado or 'DESCONOCIDO'}'. Reintentando...")
            send_keys("{ESC}")
            time.sleep(0.5)
        raise Exception(f"No se pudo seleccionar {campoEsperado} después de {maxIntentos} intentos.")

    def fnCerrarModuloProvisionesDocumentosPagar(self):
        try:
            winADR_uia = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO.*")

            while True:
                winModuloUIA = winADR_uia.child_window(title_re=r"^Provisiones de Documentos por Pagar.*", control_type="Window")

                if not winModuloUIA.exists(timeout=5):
                    log.info("Se cerró Provisiones de Documentos por Pagar")
                    break

                log.info("Cerrando módulo Provisiones de Documentos por Pagar...")
                winModuloUIA.set_focus()
                send_keys("^q")
                time.sleep(1)

            return True
        except Exception as e:
            log.error("Error cerrando Provisiones de Documentos por Pagar: " + str(e))
            return False

    def fnRetornarFilas(self, objFilas):
        filas_con_data = []

        for fila in objFilas:
            valores = []
            for ctrl in fila.descendants():
                try:
                    valor = ctrl.get_value()
                except Exception:
                    valor = ctrl.window_text()
                valor = str(valor).strip()
                if valor and valor not in ["Text1", "O_checkbox1"]:
                    valores.append(valor)
            if valores:
                filas_con_data.append(fila)
        return filas_con_data

    def fnObtenerValorCombo(self, comboCampo):
        try:
            valor = comboCampo.iface_value.CurrentValue
            if valor:
                return str(valor).strip().upper()
        except Exception:
            pass
        try:
            valor = comboCampo.legacy_properties().get("Value", "")
            if valor:
                return str(valor).strip().upper()
        except Exception:
            pass
        try:
            return str(comboCampo.window_text() or "").strip().upper()
        except Exception:
            return ""

    def fnIngresarFechasBusqueda(self, winProxPagar, pFechaDesde, pFechaHasta):
        winProxPagar.wait("visible", timeout=10)
        winProxPagar.set_focus()

        edits = winProxPagar.descendants(control_type="Edit")
        edits_fecha = [e for e in edits if e.is_enabled() and e.rectangle().top < 220]

        if len(edits_fecha) < 2:
            raise Exception("No se encontraron campos de fecha")

        txtDesde = edits_fecha[-2]
        txtHasta = edits_fecha[-1]
        btnActualizar = winProxPagar.child_window(title="Actualizar", control_type="Button")
        self.fnActualizarFecha(txtDesde, pFechaDesde)
        self.fnActualizarFecha(txtHasta, pFechaHasta)
        self.fnValidar(btnActualizar, "click")
        time.sleep(2)

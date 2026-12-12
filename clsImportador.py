import time
from pywinauto.keyboard import send_keys
from clsCompras import clsCompras
from log import log

class clsImportador(clsCompras):
    def __init__(self):
        super().__init__()

    def fnSeleccionarModulo(self, cmbModulo, pModulo):
        modulos = {1: "PROVISIONES POR PAGAR", 2: "REGISTROS DE CAJA-BANCOS"}
        while True:
            try:
                moduloSeleccionado = next((x.window_text().strip().upper() for x in cmbModulo.descendants(control_type="ListItem") if x.is_selected()), None)
                if moduloSeleccionado == modulos[pModulo]:
                    log.info(f"Módulo {modulos[pModulo]} ya está seleccionado.")
                    return

                cmbModulo.click_input()
                send_keys("{HOME}")
                send_keys(f"{{DOWN {pModulo - 1}}}")
                send_keys("{ENTER}")
                time.sleep(0.5)
                moduloSeleccionado = next((x.window_text().strip().upper() for x in cmbModulo.descendants(control_type="ListItem") if x.is_selected()), None)
                if moduloSeleccionado != modulos[pModulo]:
                    raise Exception(f"Módulo incorrecto. Esperado: {modulos[pModulo]}, seleccionado: {moduloSeleccionado}")

                break
            except Exception as e:
                log.error("Error seleccionando módulo: " + str(e))
                time.sleep(1)

    def fnSeleccionarArchivoImportacion(self, winModuloUIA, ruta):
        try:
            btnArchivo = next(ctrl for ctrl in winModuloUIA.descendants() if (ctrl.element_info.control_type == "Button" and ctrl.window_text().strip() == "..."))
            log.info("Abriendo selector de archivos...")
            btnArchivo.click_input()
            time.sleep(5)

            log.info("Escribiendo ruta del archivo...")
            send_keys("%n")
            time.sleep(0.5)
            send_keys(ruta, with_spaces=True)
            time.sleep(0.3)
            send_keys("{ENTER}")
            time.sleep(1)
        except Exception as ex:
            raise Exception("Error seleccionando archivo de importación: " + str(ex))

    def fnObtenerTotalRegistros(self, winModuloUIA, texto_label):
        controles = winModuloUIA.descendants(control_type="Text")
        label = None
        for control in controles:
            if control.window_text().strip() == texto_label:
                label = control
                break

        if not label:
            return None

        rect_label = label.rectangle()
        for control in controles:
            texto = control.window_text().strip()
            rect = control.rectangle()

            misma_fila = abs(rect.top - rect_label.top) <= 3
            esta_derecha = rect.left > rect_label.right

            if misma_fila and esta_derecha:
                try:
                    return float(texto)
                except ValueError:
                    continue
        return None

    def fnRetornarErrorImportacion(self, winADR_uia):
        try:
            winMensaje = next(c for c in winADR_uia.descendants() if (c.element_info.control_type == "Window" and "Importar Movimientos de los Módulos" in c.window_text()))
            errores = []

            for c in winMensaje.descendants():
                try:
                    valores = []
                    try:
                        valores.append(c.window_text())
                    except Exception:
                        pass
                    try:
                        valores.append(c.iface_value.CurrentValue)
                    except Exception:
                        pass
                    for valor in valores:
                        valor = str(valor or "").strip()
                        if valor:
                            errores.append(valor)
                except Exception:
                    pass
            texto = " ".join(errores)
            if "Lista de inconsistencias/errores al procesar registros" not in texto:
                return ""
            return texto
        except Exception as e:
            log.error("Error obteniendo mensaje de importación: " + str(e))
            return ""

    def fnCerrarMensajeError(self, winADR_uia):
        try:
            intento = 0
            while intento < 5:
                try:
                    winMensaje = next((c for c in winADR_uia.descendants() if c.element_info.control_type == "Window" and "Importar Movimientos de los Módulos" in c.window_text()), None)
                    if winMensaje is None:
                        break

                    contenido = " ".join(str(c.window_text() or "").strip() for c in winMensaje.descendants())
                    if "Lista de inconsistencias" not in contenido:
                        break

                    btnSalir = next(c for c in winMensaje.descendants() if c.element_info.control_type == "Button" and c.window_text().strip() == "Salir")
                    btnSalir.click_input()
                    time.sleep(1)
                    intento += 1
                except Exception:
                    break
        except Exception as e:
            log.error("Error cerrando mensaje de error: " + str(e))

    def fnImportarExcel(self, winADR, xlsx, objGrupo, pModulo=1):
        try:
            winModuloUIA = self.fnModulos(winADR)
            cmbModulo = winModuloUIA.child_window(title="cboTipoArchivo", control_type="ComboBox")
            self.fnSeleccionarModulo(cmbModulo, pModulo)

            winADR_uia, winModuloUIA = self.fnValidarNisiraAbierto()
            self.fnSeleccionarArchivoImportacion(winModuloUIA, xlsx)

            btnValidar = winModuloUIA.child_window(title_re=".*Validar.*", control_type="Button")
            btnProcesar = winModuloUIA.child_window(title_re=".*Procesar.*", control_type="Button")

            self.fnClickBoton(btnValidar, winADR_uia)
            time.sleep(1)

            self.fnAceptarMensajeSistema(winADR_uia)
            time.sleep(5)

            log.info("Validando archivo de importación...")

            pTotalRegistros = self.fnObtenerTotalRegistros(winModuloUIA, "Total registros:")
            pTotalErrados = self.fnObtenerTotalRegistros(winModuloUIA, "Total errados:")
            cantidadXlsx = objGrupo.get("cantidad", 0)

            log.info(f"Registros Excel: {pTotalRegistros} | Esperados: {cantidadXlsx} | Errados: {pTotalErrados}")

            if pTotalRegistros != cantidadXlsx:
                log.warning(f"No se procesa el archivo. Registros: {pTotalRegistros} | Esperados: {cantidadXlsx}")
                return 0

            if pTotalErrados != 0:
                log.warning(f"No se procesa el archivo. Registros errados: {pTotalErrados}")
                return 0

            self.fnClickBoton(btnProcesar, winADR_uia)
            time.sleep(1)

            self.fnConfirmarMensajeSistema(winADR_uia)
            time.sleep(2)

            pErrorImportacion = self.fnRetornarErrorImportacion(winADR_uia)
            if pErrorImportacion != "":
                log.warning(f"Error en la importación del archivo: {xlsx}")
                self.fnCerrarMensajeError(winADR_uia)
                log.error(pErrorImportacion)
                return 0

            self.fnAceptarMensajeSistema(winADR_uia)
            time.sleep(2)

            log.info(f"Archivo procesado correctamente: {xlsx} | Registros: {pTotalRegistros}")
            return int(pTotalRegistros)
        except Exception as e:
            log.error(f"Error importando archivo {xlsx}: {str(e)}")
            return 0
        finally:
            log.info(f"Finalizó proceso de importación: {xlsx}")
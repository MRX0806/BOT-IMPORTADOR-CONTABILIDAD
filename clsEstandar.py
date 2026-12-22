import base64
import os
import shutil
import time
import win32gui
import win32con
from pywinauto import Desktop
from pywinauto.keyboard import send_keys
from log import log

class clsEstandar:
    def __init__(self):
        self.existe = True

    def fnMoverArchivo( self, pNombreActual, carpeta='PROCESADOS' ):
        wRutaOrigen = os.path.join(self.wRutafile, pNombreActual)
        wRutaCarpetaDestino = os.path.join(self.wRutafile, carpeta)
        os.makedirs(wRutaCarpetaDestino, exist_ok=True)
        wRutaDestino = os.path.join(wRutaCarpetaDestino, pNombreActual)
        shutil.move(wRutaOrigen, wRutaDestino)

    def fnRenombrarArchivo( self, pNombreActual, pNombreNuevo ):
        os.makedirs(self.wRutafile, exist_ok=True)
        wRutaNombreActual = os.path.join(self.wRutafile, pNombreActual)
        wRutaNombreDestino = os.path.join(self.wRutafile, pNombreNuevo)
        os.rename( wRutaNombreActual, wRutaNombreDestino )
    #fnRenombrarArchivo

    # ###############################################################################################################
    # CONTROLES GENERALES
    # ###############################################################################################################
    def fnValidar(self, input, tipo, timeout=50):
        tiempo = 0
        while tiempo <= timeout:
            try:
                if tipo == "click":
                    input.click_input()
                if tipo == "enter":
                    input.type_keys("{ENTER}")
                return True
            except Exception:
                time.sleep(1)
            finally:
                tiempo += 1
        return False

    def fnValidarCampo(self, campo, texto):
        while True:
            try:
                campo.type_keys(texto, with_spaces=True)
                if campo.get_value() == texto:
                    break
                else:
                    campo.set_edit_text("")
            except Exception as e:
                log.warning("Error ingresando campo: " + str(e))
                ventana = Desktop(backend="uia").window(title_re=".*NISIRA ERP.*")
                login = ventana.child_window(title="Ingreso - password", control_type="Window")
                if not ventana.exists(timeout=1) or not login.exists(timeout=1):
                    raise Exception("Nisira se cerró abruptamente durante el ingreso de credenciales")

                if self.fnValidarErrorCriticoNisira():
                    raise Exception("Nisira cerrado por error crítico")
                try:
                    campo.set_edit_text("")
                except Exception:
                    raise Exception("El control del login perdió su referencia")
            finally:
                time.sleep(1)

    def fnActualizarFecha(self, pCampo, pNuevoCampo):
        while True:
            try:
                if pCampo.get_value() != pNuevoCampo:
                    pCampo.set_focus()
                    pCampo.click_input()
                    time.sleep(0.5)
                    send_keys("^a")
                    time.sleep(0.5)
                    send_keys("{BACKSPACE}")
                    time.sleep(0.5)
                    send_keys(pNuevoCampo, with_spaces=True)
                    time.sleep(0.5)
                else:
                    break
            except Exception:
                pass

    def fnControlTab(self, win, tiempo=0.5):
        win.set_focus()
        win.type_keys("{TAB}")
        time.sleep(tiempo)

    def fnControlEnter(self, win, tiempo=0.5):
        win.set_focus()
        win.type_keys("{ENTER}")
        time.sleep(tiempo)

    def fnMaximizarVentana(self, win):
        try:
            # Obtenemos el wrapper desde el inicio para trabajar siempre con el mismo tipo de objeto
            ventana = win.wrapper_object() if hasattr(win, "wrapper_object") else win
            
            if not ventana.is_maximized():
                ventana.maximize()
                time.sleep(0.5)
                
            ventana.set_focus()
            return ventana

        except Exception:
            try:
                ventana = win.wrapper_object() if hasattr(win, "wrapper_object") else win
                hwnd = ventana.handle
                
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                time.sleep(0.5)
                win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
                time.sleep(1)
                
                return ventana
            except Exception as e:
                log.error(f"No se pudo maximizar la ventana: {str(e)}")
                return win

    # ###############################################################################################################
    # AGRUPACION DE DATOS
    # ###############################################################################################################
    def fnAgruparAnioMes(self, listXlsx):
        try:
            if not listXlsx:
                log.warning("No existen servicios pendientes para buscar.")
                return {}

            grupos = {
                "OS": "",
                "cantidad": 0,
                "total": 0,
                "SOLICITUD": [],
                "DOCUMENTO": [],
                "SALDO_USUARIO": 0,
                "PLANTA": "",
                "CULTIVO": "",
            }

            for item in listXlsx:
                monto = float(item.get("IMPORTE_TOTAL") or 0)
                documento = f"RCJ {item['SERIE']}-{item['NUMERO']}"

                grupos["cantidad"] += 1
                grupos["total"] += monto
                grupos["OS"] = item.get("NRO_SERVICIO")
                grupos["SOLICITUD"].append(item.get("ID_SOLICITUD"))
                grupos["DOCUMENTO"].append(documento)
                grupos["SALDO_USUARIO"] = item.get("SALDO_USUARIO") or ""
                grupos["PLANTA"] = item.get("PLANTA") or ""
                grupos["CULTIVO"] = item.get("CULTIVO") or ""

            return grupos
        except Exception as e:
            log.error("Error agrupando cuentas por pagar: " + str(e))
            return {}
        finally:
            time.sleep(1)

    # ###############################################################################################################
    # ARCHIVOS
    # ###############################################################################################################
    def fnLimpiarCarpeta(self):
        try:
            if not os.path.exists(self.wRutafile):
                return False
            for elemento in os.listdir(self.wRutafile):
                ruta_elemento = os.path.join(self.wRutafile, elemento)
                if os.path.isfile(ruta_elemento) or os.path.islink(ruta_elemento):
                    os.remove(ruta_elemento)
                elif os.path.isdir(ruta_elemento):
                    shutil.rmtree(ruta_elemento)
            return True
        except Exception:
            return False

    def fnConvertidorBase64(self, objXlsx):
        try:
            objListado = []
            if not objXlsx:
                log.info("No existen servicios pendientes para buscar.")
                return []

            for xlxs in objXlsx:
                base64_excel = xlxs.get("fileBase64")
                nombre_archivo = xlxs.get("fileName")

                if not base64_excel or not nombre_archivo:
                    return None

                ruta_salida = os.path.join(self.wRutafile, nombre_archivo)
                contenido = base64.b64decode(base64_excel)

                with open(ruta_salida, "wb") as archivo:
                    archivo.write(contenido)

                nombreParse = nombre_archivo.replace(".xlsx", "")
                objListado.append({"nombre": nombreParse, "ruta": ruta_salida})
            return objListado
        except Exception as e:
            log.error(f"Error al descargar el archivo: {str(e)}")
            return None
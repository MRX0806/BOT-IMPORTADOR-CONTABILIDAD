import time
from datetime import datetime
from pywinauto import Desktop
from pywinauto.keyboard import send_keys
from clsNisira import clsNisira
from log import log

class clsCambioPeriodo(clsNisira):
    def __init__(self):
        super().__init__()

    # ============================================================
    # PERIODO
    # ============================================================
    def fnActualizarPeriodo(self, winADR):
        winADR_uia = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO*")
        try:
            winModuloUIA = winADR_uia.child_window(title_re=r"^Seleccionar Periodo de Trabajo.*", control_type="Window")
            if winModuloUIA.exists(timeout=10):
                winModuloUIA = winModuloUIA.wrapper_object()
                winModuloUIA.set_focus()
                log.info("Periodo de Trabajo ya está abierto.")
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

        log.info("Abriendo Periodo de Trabajo")
        while True:
            try:
                winADR.set_focus()
                send_keys("%")
                send_keys("{RIGHT 6}")
                self.fnValidar(winADR, "enter")
                time.sleep(1)

                send_keys("{DOWN 1}")
                time.sleep(1)
                self.fnValidar(winADR, "enter")

                winModuloUIA = winADR_uia.child_window(title_re=r"^Seleccionar Periodo de Trabajo.*", control_type="Window")
                if winModuloUIA.exists(timeout=10):
                    winModuloUIA.set_focus()
                    return winModuloUIA
            except Exception as e:
                log.error("ERROR Seleccionar Periodo de Trabajo: " + str(e))
                time.sleep(1)

    def fnCambiarPeriodo(self, winADR, pAnioXlsx, pMesXlsx):
        mesActual = datetime.now().month
        anioActual = datetime.now().year

        if pMesXlsx == mesActual and int(pAnioXlsx) == anioActual:
            return

        winPeriodo = self.fnActualizarPeriodo(winADR)
        if pMesXlsx != mesActual:
            cmbMes = winPeriodo.child_window(title="cbomes", control_type="ComboBox")
            self.fnSeleccionarMes(winPeriodo, cmbMes, pMesXlsx)

        if int(pAnioXlsx) != anioActual:
            txtAnio = winPeriodo.child_window(title="Text1", control_type="Edit")
            self.fnSeleccionarAnio(txtAnio, int(pAnioXlsx))

        btnAceptarPeriodo = winPeriodo.child_window(title="Aceptar", control_type="Button")
        btnAceptarPeriodo.wait("enabled", timeout=20)
        btnAceptarPeriodo.click_input()

    def fnSeleccionarAnio(self, txtAnio, pAnio):
        while True:
            try:
                txtAnio.click_input()
                txtAnio.type_keys("^a")
                txtAnio.type_keys(str(pAnio))
                time.sleep(0.5)

                anioSeleccionado = txtAnio.get_value().strip()
                if anioSeleccionado != str(pAnio):
                    raise Exception(f"Año incorrecto. Esperado: {pAnio}, seleccionado: {anioSeleccionado}")

                break
            except Exception as e:
                log.warning("Error seleccionando año: " + str(e))
                time.sleep(1)
            finally:
                time.sleep(0.5)

    def fnSeleccionarMes(self, winPeriodo, cmbMes, pMes):
        meses = {1: "ENERO", 2: "FEBRERO", 3: "MARZO", 4: "ABRIL", 5: "MAYO", 6: "JUNIO", 7: "JULIO", 8: "AGOSTO", 9: "SETIEMBRE", 10: "OCTUBRE", 11: "NOVIEMBRE", 12: "DICIEMBRE"}
        while True:
            try:
                cmbMes.click_input()
                send_keys("{HOME}")
                send_keys(f"{{DOWN {pMes}}}")
                send_keys("{ENTER}")
                time.sleep(0.5)

                mesSeleccionado = next((x.window_text().strip().upper() for x in winPeriodo.descendants(control_type="ListItem") if x.is_selected()), None)
                if mesSeleccionado != meses[pMes]:
                    raise Exception(f"Mes incorrecto. Esperado: {meses[pMes]}, seleccionado: {mesSeleccionado}")

                log.info(f"Mes seleccionado correctamente: {mesSeleccionado}")
                break
            except Exception as e:
                log.warning("Error seleccionando mes: " + str(e))
                time.sleep(1)
            finally:
                time.sleep(0.5)

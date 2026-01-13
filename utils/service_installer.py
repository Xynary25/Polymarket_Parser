import sys
import subprocess
import json
import os
import win32serviceutil
import win32service
import win32event
import servicemanager
import threading
from config import config
from utils.logger import setup_logger

logger = setup_logger()


class PolymarketService(win32serviceutil.ServiceFramework):
    _svc_name_ = config.SERVICE_NAME
    _svc_display_name_ = config.SERVICE_DISPLAY_NAME
    _svc_description_ = config.SERVICE_DESCRIPTION

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        self.is_running = False

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        win32event.SetEvent(self.hWaitStop)
        self.is_running = False

    def SvcDoRun(self):
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, '')
        )

        self.is_running = True
        self.main()

    def main(self):
        """Основной цикл работы сервиса"""
        from main import run_as_service

        # Запуск основной логики в отдельном потоке
        service_thread = threading.Thread(target=run_as_service)
        service_thread.daemon = True
        service_thread.start()

        # Ожидание остановки сервиса
        win32event.WaitForSingleObject(self.hWaitStop, win32event.INFINITE)


class ServiceInstaller:
    def __init__(self):
        self.service_name = config.SERVICE_NAME

    def install(self):
        """Установка службы"""
        try:
            # Проверка, установлена ли служба
            if self.is_installed():
                logger.info(f"🔄 Служба '{self.service_name}' уже установлена, перезапускаем...")
                self.uninstall()

            # Установка службы
            exe_path = os.path.abspath(sys.executable)
            script_path = os.path.abspath(__file__)

            command = f'"{exe_path}" "{script_path}" --service'

            win32serviceutil.InstallService(
                self.service_name,
                self.service_name,
                config.SERVICE_DISPLAY_NAME,
                startType=win32service.SERVICE_AUTO_START,
                errorControl=win32service.SERVICE_ERROR_NORMAL,
                binaryPathName=command,
                description=config.SERVICE_DESCRIPTION
            )

            # Запуск службы
            self.start()

            logger.info(f"✅ Служба '{self.service_name}' успешно установлена и запущена")
            return True

        except Exception as e:
            logger.error(f"❌ Ошибка установки службы: {str(e)}")
            return False

    def uninstall(self):
        """Удаление службы"""
        try:
            if self.is_installed():
                self.stop()
                win32serviceutil.RemoveService(self.service_name)
                logger.info(f"✅ Служба '{self.service_name}' успешно удалена")
                return True
            return False
        except Exception as e:
            logger.error(f"❌ Ошибка удаления службы: {str(e)}")
            return False

    def start(self):
        """Запуск службы"""
        try:
            if self.is_installed():
                win32serviceutil.StartService(self.service_name)
                logger.info(f"✅ Служба '{self.service_name}' успешно запущена")
                return True
            return False
        except Exception as e:
            logger.error(f"❌ Ошибка запуска службы: {str(e)}")
            return False

    def stop(self):
        """Остановка службы"""
        try:
            if self.is_installed():
                win32serviceutil.StopService(self.service_name)
                logger.info(f"✅ Служба '{self.service_name}' успешно остановлена")
                return True
            return False
        except Exception as e:
            logger.error(f"❌ Ошибка остановки службы: {str(e)}")
            return False

    def is_installed(self):
        """Проверка установки службы"""
        try:
            return win32serviceutil.QueryServiceStatus(self.service_name) is not None
        except:
            return False

    def is_running(self):
        """Проверка запущенности службы"""
        try:
            status = win32serviceutil.QueryServiceStatus(self.service_name)
            return status[1] == win32service.SERVICE_RUNNING
        except:
            return False


def install_service():
    """Установка службы через командную строку"""
    installer = ServiceInstaller()
    return installer.install()


def uninstall_service():
    """Удаление службы через командную строку"""
    installer = ServiceInstaller()
    return installer.uninstall()


if __name__ == '__main__':
    win32serviceutil.HandleCommandLine(PolymarketService)
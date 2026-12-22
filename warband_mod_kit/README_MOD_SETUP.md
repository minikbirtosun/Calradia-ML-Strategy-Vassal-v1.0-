# ML Strategy Vassal – Warband Mod Kurulum ve Derleme Kılavuzu

Bu klasör, eğitilmiş Makine Öğrenmesi (RL) strateji derebeyini **Mount & Blade: Warband** içine **sıfır ek kurulumla (Seçenek A)** gömmek için gereken tüm Module System parçalarını içerir.

## 1. Oyun Mod Klasörü
* Mod klasörü: `C:\Program Files (x86)\Mount&Blade Warband\Modules\ML_Strategy_Vassal`
* Orijinal `Native` klasörüne dokunulmaz; tüm değişiklikler `ML_Strategy_Vassal` içine derlenir.

## 2. Module System ile Derleme (Resmi TaleWorlds Kiti)
1. TaleWorlds resmi **Warband Module System** (1.158 / 1.171) arşivini açın.
2. `module_info.py` içinde `export_dir` satırını şu şekilde ayarlayın:
   ```python
   export_dir = "C:/Program Files (x86)/Mount&Blade Warband/Modules/ML_Strategy_Vassal/"
   ```
3. `module_constants.py` sonuna şu satırı ekleyin:
   ```python
   slot_troop_ml_profile = 250  # 0=Aggressive, 1=Balanced, 2=Defensive
   ```
4. `outputs/warband_ml_vassal_script.py` dosyasını Module System klasörüne kopyalayın ve `module_scripts.py` sonuna ekleyin:
   ```python
   from warband_ml_vassal_script import ML_VASSAL_SCRIPTS
   scripts.extend(ML_VASSAL_SCRIPTS)
   ```
5. `warband_mod_kit/module_dialogs_snippet.py` içindeki `ML_VASSAL_DIALOGS` listesini `module_dialogs.py` içine ekleyin.
6. `warband_mod_kit/module_simple_triggers_snippet.py` içindeki `ML_VASSAL_SIMPLE_TRIGGER` tetikleyicisini `module_simple_triggers.py` içine ekleyin.
7. `build_module.bat` dosyasını çalıştırın.
8. Warband Launcher’ı açıp mod listesinden **ML_Strategy_Vassal** modunu seçip oynayın!

## 3. ModDB Yayını
Derlenen `ML_Strategy_Vassal` klasörünü `.zip` haline getirip doğrudan ModDB’ye yükleyebilirsiniz. Oyuncuların Python veya ek bir kütüphane kurmasına gerek yoktur.

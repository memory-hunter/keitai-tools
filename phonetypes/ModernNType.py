from phonetypes.PhoneType import PhoneType
import os
import logging
import shutil
from util.jam_utils import parse_valid_name, fmt_spsize_header, parse_props_plaintext, find_plausible_keywords_for_validity
from util.structure_utils import create_target_folder

logger = logging.getLogger(__name__)

class ModernNType(PhoneType):
    """
    A class to represent a Modern NEC file structure type, and its extraction method.

    Description:
    - Top folder contains numbered folders starting from 0.
    - Each numbered folder contains a adf, jar, sp file, and possibly a mini file.
    """

    def extract(self, top_folder_directory):
        """
        Extract games from the top folder directory in a Modern NEC phone file structure.

        :param top_folder_directory: Top folder directory to extract games from.
        """

        def process_subdirectory(subfolder, target_directory):
            logger.info('-' * 80)

            files = os.listdir(subfolder)

            next_adf = next((f for f in files if f.lower().startswith('adf')), None)
            if not next_adf:
                logger.debug(f"No ADF file found in {subfolder}. Skipping.")
                return

            adf_file_path = os.path.join(subfolder, next_adf)

            adf_index = os.path.basename(subfolder)

            adf_file = open(os.path.join(subfolder, adf_file_path), 'rb').read()

            for offset in self.plaintext_cutoff_offsets:
                if b'\x00' in adf_file[offset:] or len(adf_file[offset:]) == 0:
                    logger.debug(f"Plaintext cutoff not good for offset {offset}. Trying next offset.")
                    continue
                else:
                    logger.debug(f"Plaintext cutoff found at offset {offset}.")
                    adf_file = adf_file[offset:]
                    for encoding in self.encodings:
                        try:
                            adf_file = adf_file.decode(encoding)
                            used_encoding = encoding
                            break
                        except UnicodeDecodeError:
                            logger.debug(f"UnicodeDecodeError with {encoding}. Trying next encoding.")
                    else:
                        logger.warning("Could not decode ADF file. Skipping.")
                        return
                    break
            else:
                logger.warning("Plaintext cutoff not found. Skipping.")
                return

            if not find_plausible_keywords_for_validity(adf_file):
                logger.warning(f"{subfolder} does not contain all required keywords. Skipping.")
                return

            jam_props = parse_props_plaintext(adf_file)

            app_name = None
            package_url = None
            try:
                package_url = jam_props['PackageURL']
            except KeyError:
                logger.warning(f"No PackageURL found in {next_adf}.")

            if package_url:
                try:
                    app_name = parse_valid_name(package_url)
                except ValueError as e:
                    logger.warning(e.args[0])

            if not app_name:
                package_url_candidates = [value for value in jam_props.values() if value.find('http') != -1 and value.find(' ') == -1]
                for package_url in package_url_candidates:
                    try:
                        app_name = parse_valid_name(package_url)
                    except ValueError as e:
                        logger.warning(e.args[0])
                if not app_name:
                    logger.warning(f"No valid app name found in {adf_file_path}. Using base name.")
                    app_name = 'adf' + adf_index

            if os.path.exists(os.path.join(target_directory, f"{app_name}.jam")):
                logger.warning(f"{app_name}.jam already exists in {target_directory}.")
                app_name = f"{app_name}_{self.duplicate_count+1}"
                self.duplicate_count += 1

            jar_file_path = os.path.join(subfolder, f"jar")
            sp_file_path = os.path.join(subfolder, f"sp")
            mini_file_path = os.path.join(subfolder, f"mini")

            with open(os.path.join(target_directory, f"{app_name}.jam"), 'w', encoding=used_encoding) as f:
                f.write(adf_file)
            if os.path.exists(jar_file_path):
               shutil.copy(jar_file_path, os.path.join(target_directory, f"{app_name}.jar"))
            else:
                jar_file_path = os.path.join(subfolder, f"JAR")
                if os.path.exists(jar_file_path):
                    shutil.copy(jar_file_path, os.path.join(target_directory, f"{app_name}.jar"))
            if os.path.exists(sp_file_path):
                sp_size_list = jam_props['SPsize'].split(',')
                sp_size_list = [int(sp_size) for sp_size in sp_size_list]
                sp_header = fmt_spsize_header(sp_size_list)
                with open(sp_file_path, 'rb') as sp:
                    with open(os.path.join(target_directory, f"{app_name}.sp"), 'wb') as f:
                        f.write(sp_header)
                        f.write(sp.read())
            else:
                sp_file_path = os.path.join(subfolder, f"SP")
                if os.path.exists(sp_file_path):
                    sp_size_list = jam_props['SPsize'].split(',')
                    sp_size_list = [int(sp_size) for sp_size in sp_size_list]
                    sp_header = fmt_spsize_header(sp_size_list)
                    with open(sp_file_path, 'rb') as sp:
                        with open(os.path.join(target_directory, f"{app_name}.sp"), 'wb') as f:
                            f.write(sp_header)
                            f.write(sp.read())
            if os.path.exists(mini_file_path):
                    shutil.copy(mini_file_path, os.path.join(target_directory, f"{app_name}_mini.jar"))
            else:
                mini_file_path = os.path.join(subfolder, f"MINI")
                if os.path.exists(mini_file_path):
                    shutil.copy(mini_file_path, os.path.join(target_directory, f"{app_name}_mini.jar"))

            logger.info(f"Processed: {subfolder} -> {app_name}")

        target_directory = create_target_folder(top_folder_directory)

        for folder in os.listdir(top_folder_directory):
            folder_path = os.path.join(top_folder_directory, folder)
            if os.path.isdir(folder_path):
                process_subdirectory(folder_path, target_directory)


    def test_structure(self, top_folder_directory):
        """
        Test the structure of the top folder directory to see if it is of Modern NEC file structure type.

        :param top_folder_directory: Top folder directory to test the structure of.
        """
        if not(any(folder.isdigit() for folder in os.listdir(top_folder_directory))):
            return None

        for _, folders, _ in os.walk(top_folder_directory):
            folders = [folder for folder in folders if folder.isdigit()]
            for folder in folders:
                folder_path = os.path.join(top_folder_directory, folder)
                if not os.listdir(folder_path):
                    continue
                if not any(f.lower().startswith('adf') for f in os.listdir(folder_path)):
                    return None

        if os.path.exists(os.path.join(top_folder_directory, "FJJAM.DB")):
            return None

        return "ModernN"

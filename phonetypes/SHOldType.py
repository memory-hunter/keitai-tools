from phonetypes.PhoneType import PhoneType
import os
import logging
import shutil
from util.jam_utils import parse_props_plaintext, parse_valid_name, fmt_spsize_header, find_plausible_keywords_for_validity, is_valid_sh_header, filter_sdf_fields, fmt_plaintext_jam
from util.structure_utils import create_target_folder

logger = logging.getLogger(__name__)

class SHOldType(PhoneType):
    """
    A class to represent old SH phone type of structure with its extraction method.

    Description:
    - Top folders containing apps have folders ending names with .JAV
    - In the folders, there is a .UNQ file, with .ADF, .JAR, .SCP.
    """

    def extract(self, top_folder_directory):
        """
        Extract games from the top folder directory in a SH phone file structure.

        :param top_folder_directory: Top folder directory to extract games from.
        """
        target_directory = create_target_folder(top_folder_directory)

        def process_folder(directory):
            logger.info('-' * 80)

            adf_name = None
            adf_ext = None
            jar_ext = None
            scp_ext = None
            for file in os.listdir(directory):
                if str(file).lower().endswith(".adf"):
                    adf_name = str(file).split(".")[0]
                    adf_ext = str(file).split(".")[1]
                    adf_file = open(os.path.join(directory, file), 'rb').read()
                    for encoding in self.encodings:
                        try:
                            jam_file = adf_file.decode(encoding)
                            used_encoding = encoding
                            break
                        except UnicodeDecodeError:
                            logger.debug(f"UnicodeDecodeError with {encoding}. Trying next encoding.")
                    else:
                        logger.warning(f"Could not read JAM file {file}. Skipping.")
                        return
                    if not find_plausible_keywords_for_validity(adf_file):
                        logger.warning(f"Skipping file {adf_name}: No minimal required keywords found for the .adf to have a valid JAM file.")
                        return
                    jam_props = parse_props_plaintext(jam_file)
                elif str(file).lower().endswith(".jar"):
                    jar_ext = str(file).split('.')[1]
                elif str(file).lower().endswith(".scp"):
                    scp_ext = str(file).split(".")[1]

            if adf_ext is None:
                logger.warning("ADF file not found. Skipping.")
                return

            package_url = jam_props.get('PackageURL')
            app_name = None
            if package_url:
                try:
                    app_name = parse_valid_name(package_url)
                except ValueError as e:
                    logger.warning(e.args[0])

            if not app_name:
                package_url_candidates = [value for value in jam_props.values() if 'http' in value and ' ' not in value]
                for package_url in package_url_candidates:
                    try:
                        app_name = parse_valid_name(package_url)
                    except ValueError as e:
                        logger.warning(e.args[0])
                if app_name is None:
                    logger.warning(f"No valid app name found in {file}. Using base name.")
                    app_name = adf_name

            if os.path.exists(os.path.join(target_directory, f"{app_name}.jam")):
                logger.warning(f"{app_name}.jam already exists in {target_directory}.")
                app_name = f"{app_name}_{self.duplicate_count + 1}"
                self.duplicate_count += 1

            try:
                shutil.copyfile(os.path.join(directory, f"{adf_name}.{jar_ext}"), os.path.join(target_directory, f"{app_name}.jar"))
            except Exception:
                logger.warning("JAR file not found. Skipping.")
                return

            if scp_ext is not None:
                scp_file_path = os.path.join(directory, f"{adf_name}.{scp_ext}")
                if os.path.exists(scp_file_path):
                    sp_sizes = jam_props.get('SPsize', '').split(',')
                    sp_sizes = [int(sp_size) for sp_size in sp_sizes if sp_size.isdigit()]
                    header = fmt_spsize_header(sp_sizes)
                    with open(scp_file_path, 'rb') as scp_file:
                        with open(os.path.join(target_directory, f"{app_name}.sp"), 'wb') as f:
                            f.write(header)
                            f.write(scp_file.read())

            try:
                shutil.copyfile(os.path.join(directory, f"{adf_name}.{adf_ext}"), os.path.join(target_directory, f"{app_name}.jam"))
            except Exception:
                logger.warning("JAM can't be written. Skipping.")
                return

            logger.info(f"Processed: {adf_name} -> {app_name}")

        files = os.listdir(top_folder_directory)

        for dir in files:
            directory = os.path.join(top_folder_directory, dir)
            if os.path.isdir(directory):
                process_folder(directory)

    def test_structure(self, top_folder_directory):
        """
        Test the structure of the top folder directory to see if it is of Old SH type.

        :param top_folder_directory: Top folder directory to extract games from.
        """
        files = os.listdir(top_folder_directory)
        if not any(str(dir).lower().endswith(".jav") for dir in files):
            return None

        return "SHOld"

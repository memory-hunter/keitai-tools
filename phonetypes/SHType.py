from phonetypes.PhoneType import PhoneType
import os
import logging
import struct
from util.jam_utils import parse_props_plaintext, parse_valid_name, fmt_spsize_header, find_plausible_keywords_for_validity, is_valid_sh_header, filter_sdf_fields, fmt_plaintext_jam
from util.structure_utils import create_target_folder

logger = logging.getLogger(__name__)

class SHType(PhoneType):
    """
    A class to represent a SH phone type of structure with its extraction method.

    Description:
    - Top folder contains .apl and .scp files with same names.
    - .scp files are direct .sp files.
    - .apl file contains headers and contents of (not limited to these, since other files need to be discovered):
        - jam file
        - sdf file
        - icon160 file
        - icon48 file
        - jar file
    """

    def extract(self, top_folder_directory):
        """
        Extract games from the top folder directory in a SO phone file structure.

        :param top_folder_directory: Top folder directory to extract games from.
        """
        target_directory = create_target_folder(top_folder_directory)

        def process_file(apl_file_path):
            logger.info('-' * 80)

            apl_name = os.path.basename(apl_file_path).split('.')[0]

            apl_contents = open(apl_file_path, 'rb').read()
            if not find_plausible_keywords_for_validity(apl_contents):
                logger.warning(f"Skipping file {apl_name}: No minimal required keywords found for the .apl to have a valid JAM file.")
                return

            valid_offset = -1

            with open(apl_file_path, 'rb') as apl_file:
                size_header = apl_file.read(max(self.sh_type_offsets) + 32)
                for offset in self.sh_type_offsets:
                    if is_valid_sh_header(size_header, offset):
                        if offset != 0:
                            num_integers = offset // 4
                            format_string = f'<{"I" * num_integers}'
                            unpacked_values = struct.unpack(format_string, size_header[:offset])

                            jam_size, sdf_size, unknown_size1, icon160_size, icon48_size, *extra_sizes, jar_size = unpacked_values

                        valid_offset = offset
                        logger.debug(f"Valid header found at offset {offset}")
                        break
                else:
                    logger.warning(f"Skipping file {apl_name}. It has no known offsets as a header for sizes.")
                    return

                apl_file.seek(offset)

                if valid_offset == 0:
                    logger.debug("Assuming linear JAM + SDF + ICON + ... + JAR structure.")
                    whole_content = apl_file.read()
                    gif_pos = whole_content.find(b"GIF89a")
                    jar_pos = whole_content.find(b"\x50\x4B\x03\04")
                    if gif_pos > jar_pos:
                        gif_pos = -1
                    if jar_pos == -1:
                        logger.warning(f"Skipping file {apl_name}: Unknown format.")
                        return
                    jam_file = whole_content[:jar_pos if gif_pos == -1 else gif_pos]
                    jar_file = whole_content[jar_pos:]
                    jam_size = len(jam_file)
                    jar_size = len(jar_file)
                    sdf_size = 0
                elif valid_offset != 0:
                    jam_file = apl_file.read(jam_size)
                    sdf_file = apl_file.read(sdf_size)
                    unknown1_file = apl_file.read(unknown_size1)
                    for idx, extra_size in enumerate(extra_sizes):
                        extra_file = apl_file.read(extra_size)
                    icon160_file = apl_file.read(icon160_size)
                    icon48_file = apl_file.read(icon48_size)
                    jar_file = apl_file.read(jar_size)

                for encoding in self.encodings:
                    try:
                        jam_file = jam_file.decode(encoding)
                        used_encoding = encoding
                        break
                    except UnicodeDecodeError:
                        logger.debug(f"UnicodeDecodeError with {encoding}. Trying next encoding.")
                else:
                    logger.warning(f"Could not read JAM file {apl_name}. Skipping.")
                    return

                jam_props = parse_props_plaintext(jam_file)

                if valid_offset == 0:
                    jam_props, sdf_props = filter_sdf_fields(jam_props)
                    jam_file = fmt_plaintext_jam(jam_props)
                    sdf_file = fmt_plaintext_jam(sdf_props).encode()
                    sdf_size = len(sdf_file)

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
                        logger.warning(f"No valid app name found in {apl_file_path}. Using base name.")
                        app_name = apl_name

                if os.path.exists(os.path.join(target_directory, f"{app_name}.jam")):
                    logger.warning(f"{app_name}.jam already exists in {target_directory}.")
                    app_name = f"{app_name}_{self.duplicate_count + 1}"
                    self.duplicate_count += 1

                scp_file_path = os.path.join(os.path.dirname(apl_file_path), f"{apl_name}.scp")
                if os.path.exists(scp_file_path):
                    sp_sizes = jam_props.get('SPsize', '').split(',')
                    sp_sizes = [int(sp_size) for sp_size in sp_sizes if sp_size.isdigit()]
                    header = fmt_spsize_header(sp_sizes)
                    with open(scp_file_path, 'rb') as scp_file:
                        with open(os.path.join(target_directory, f"{app_name}.sp"), 'wb') as f:
                            f.write(header)
                            f.write(scp_file.read())

                if jam_size > 0:
                    with open(os.path.join(target_directory, f"{app_name}.jam"), 'w', encoding=used_encoding) as f:
                        f.write(jam_file)

                if sdf_size > 0:
                    with open(os.path.join(target_directory, f"{app_name}.sdf"), 'wb') as f:
                        f.write(sdf_file)

                if jar_size > 0:
                    with open(os.path.join(target_directory, f"{app_name}.jar"), 'wb') as f:
                        f.write(jar_file)

                logger.info(f"Processed: {apl_name} -> {app_name}")

        files = os.listdir(top_folder_directory)

        apl_files = [f for f in files if f.lower().endswith('.apl')]

        for apl_file in apl_files:
            apl_file_path = os.path.join(top_folder_directory, apl_file)
            process_file(apl_file_path)

    def test_structure(self, top_folder_directory):
        """
        Test the structure of the top folder directory to see if it is of SH type.

        :param top_folder_directory: Top folder directory to extract games from.
        """
        files = os.listdir(top_folder_directory)
        subdirectories = [f for f in files if os.path.isdir(os.path.join(top_folder_directory, f))]
        if subdirectories:
            return None

        apl_scp_files = [f for f in files if f.lower().endswith('.apl') or f.lower().endswith('.scp')]
        if not apl_scp_files:
            return None

        return "SH"

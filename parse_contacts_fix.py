def parse_contacts_from_soup(soup):
    """
    Надежный парсинг контактов для связи с сайта Кармета.
    Извлекает только полные контакты (с конкретным лицом и телефоном).
    """
    contacts = {
        'name': 'Не указано',
        'email': 'Не указан',
        'phone': 'Не указан'
    }
    
    try:
        # Получаем весь текст страницы
        all_text = soup.get_text(separator='\n', strip=True)
        
        # ПОИСК ИМЕНИ
        contact_name = ''
        
        # 1. Ищем блок "Контакты для связи" и берем оттуда имя
        contacts_match = re.search(r'Контакты для связи\s*(.*?)(?:Эл\. почта|Email|Телефон|Контакты площадки|$)', all_text, re.IGNORECASE | re.DOTALL)
        if contacts_match:
            contacts_block = contacts_match.group(1).strip()
            # Ищем имя заглавными буквами (например, КАЙРАТ МУКАШЕВ)
            name_match = re.search(r'\b([А-ЯЁ]{2,}\s+[А-ЯЁ]{2,}(?:\s+[А-ЯЁ]{2,})?)\b', contacts_block)
            if name_match:
                contact_name = name_match.group(1).strip()
                logger.info(f"✅ Найдено имя в блоке контактов: {contact_name}")
        
        # 2. Если не нашли, ищем паттерн "Контактное лицо:"
        if not contact_name:
            contact_pattern = re.search(r'Контактное лицо[:\s]+([А-ЯЁа-яё\s]+?)(?:\n|Эл\. почта|Email|Телефон)', all_text, re.IGNORECASE)
            if contact_pattern:
                contact_name = contact_pattern.group(1).strip()
                logger.info(f"✅ Найдено имя через 'Контактное лицо': {contact_name}")
        
        # 3. Если не нашли, ищем любой текст заглавными буквами из 2+ слов
        if not contact_name:
            name_matches = re.findall(r'\b([А-ЯЁ]{2,}\s+[А-ЯЁ]{2,}(?:\s+[А-ЯЁ]{2,})?)\b', all_text)
            for name_candidate in name_matches:
                # Пропускаем служебные фразы
                if any(skip in name_candidate for skip in ['QARMET', 'ЗАКУПК', 'ТЕНДЕР', 'КОНКУРС']):
                    continue
                contact_name = name_candidate.strip()
                logger.info(f"✅ Найдено имя (заглавные буквы): {contact_name}")
                break
        
        if contact_name:
            contacts['name'] = contact_name
        
        # ПОИСК EMAIL
        contact_email = ''
        
        # 1. Ищем email в блоке "Контакты для связи"
        if contacts_match:
            contacts_block = contacts_match.group(1).strip()
            email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', contacts_block)
            if email_match:
                email_val = email_match.group(0)
                if 'qpartners' not in email_val.lower() and 'support' not in email_val.lower():
                    contact_email = email_val
                    logger.info(f"✅ Найден email в блоке контактов: {contact_email}")
        
        # 2. Ищем email рядом с именем
        if not contact_email and contact_name:
            # Ищем email в пределах 200 символов после имени
            name_pos = all_text.find(contact_name)
            if name_pos >= 0:
                context = all_text[name_pos:name_pos+200]
                email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', context)
                if email_match:
                    email_val = email_match.group(0)
                    if 'qpartners' not in email_val.lower() and 'support' not in email_val.lower():
                        contact_email = email_val
                        logger.info(f"✅ Найден email рядом с именем: {contact_email}")
        
        # 3. Ищем любой email (кроме qpartners/support)
        if not contact_email:
            all_emails = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', all_text)
            for email in all_emails:
                if 'qpartners' not in email.lower() and 'support' not in email.lower():
                    contact_email = email
                    logger.info(f"✅ Найден альтернативный email: {contact_email}")
                    break
        
        if contact_email:
            contacts['email'] = contact_email
        
        # ПОИСК ТЕЛЕФОНА
        contact_phone = ''
        
        # 1. Ищем телефон в блоке "Контакты для связи"
        if contacts_match:
            contacts_block = contacts_match.group(1).strip()
            phone_match = re.search(r'\+?7[\s\-]?\(?\d{3}\)?[\s\-]?\d{2,3}[\s\-]?\d{2}[\s\-]?\d{2}', contacts_block)
            if phone_match:
                contact_phone = phone_match.group(0).strip()
                logger.info(f"✅ Найден телефон в блоке контактов: {contact_phone}")
        
        # 2. Ищем телефон рядом с именем
        if not contact_phone and contact_name:
            name_pos = all_text.find(contact_name)
            if name_pos >= 0:
                context = all_text[name_pos:name_pos+200]
                phone_match = re.search(r'\+?7[\s\-]?\(?\d{3}\)?[\s\-]?\d{2,3}[\s\-]?\d{2}[\s\-]?\d{2}', context)
                if phone_match:
                    contact_phone = phone_match.group(0).strip()
                    logger.info(f"✅ Найден телефон рядом с именем: {contact_phone}")
        
        # 3. Ищем телефон после слова "Телефон:"
        if not contact_phone:
            phone_pattern = re.search(r'Телефон[:\s]+([+\d\s\(\)\-]{10,})', all_text, re.IGNORECASE)
            if phone_pattern:
                phone_raw = phone_pattern.group(1).strip()
                # Извлекаем только цифры и +
                phone_match = re.search(r'\+?7[\s\-]?\(?\d{3}\)?[\s\-]?\d{2,3}[\s\-]?\d{2}[\s\-]?\d{2}', phone_raw)
                if phone_match:
                    contact_phone = phone_match.group(0).strip()
                    logger.info(f"✅ Найден телефон через 'Телефон:': {contact_phone}")
        
        # 4. Ищем любой телефон на странице
        if not contact_phone:
            phone_match = re.search(r'\+?7[\s\-]?\(?\d{3}\)?[\s\-]?\d{2,3}[\s\-]?\d{2}[\s\-]?\d{2}', all_text)
            if phone_match:
                contact_phone = phone_match.group(0).strip()
                logger.info(f"✅ Найден альтернативный телефон: {contact_phone}")
        
        if contact_phone:
            contacts['phone'] = contact_phone
        
        # Логируем результат
        if contact_name or contact_email or contact_phone:
            logger.info(f"✅ Полные контакты найдены: {contacts}")
        else:
            logger.warning("⚠️ Контакты не найдены на странице")
            
    except Exception as e:
        logger.error(f"Ошибка при парсинге контактов: {e}")
    
    return contacts

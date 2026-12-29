package com.farisjaved.tradedesk

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class BrandingTest {
    @Test fun developerSignatureIsFaris() {
        assertEquals("Faris Ali Javed", Branding.DEVELOPER_NAME)
        assertEquals("Faris Ali Javed", Branding.DEVELOPER_SIGNATURE)
        assertEquals("Developed by Faris Ali Javed", Branding.DEVELOPER_CREDIT)
        assertEquals("FJ", Branding.DEVELOPER_MONOGRAM)
        assertTrue(Branding.COPYRIGHT.contains("Faris Ali Javed"))
    }
}

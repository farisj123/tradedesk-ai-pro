package com.farisjaved.tradedesk

import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test

class LeadRulesTest {
    @Test fun bands() {
        assertEquals("Hot", LeadRules.bandFor(85))
        assertEquals("Warm", LeadRules.bandFor(50))
        assertEquals("Cool", LeadRules.bandFor(10))
    }
    @Test fun terminalLeadsHaveNoNextStatus() {
        assertTrue(LeadRules.nextStatuses("Won").isEmpty())
        assertTrue(LeadRules.nextStatuses("Lost").isEmpty())
        assertTrue(LeadRules.nextStatuses("New").contains("Booked"))
    }
    @Test fun validation() {
        assertTrue(LeadRules.validPassword("1234567890"))
        assertFalse(LeadRules.validPassword("short"))
        assertTrue(LeadRules.validEmail("a@b.co.uk"))
        assertFalse(LeadRules.validEmail("not-an-email"))
    }
    @Test fun leadParsing() {
        val lead = Lead.fromJson(JSONObject("""{"id":7,"trade":"Electrical","job":"No power","status":"New","score":85,"band":"Hot"}"""))
        assertEquals(7L, lead.id); assertEquals("Hot", lead.band); assertFalse(lead.isTerminal)
    }
}

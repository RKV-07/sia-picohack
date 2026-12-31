package com.sia.core

import com.sun.net.httpserver.HttpServer
import java.net.InetSocketAddress
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import kotlin.concurrent.thread
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertIs
import kotlin.test.assertSame
import kotlin.test.assertTrue

class AppFlowTest {
    private fun res(name: String) =
        checkNotNull(javaClass.classLoader.getResource(name)) { "missing $name" }.readText()

    private val loaded = assertIs<SceneBundle.Result.Loaded>(SceneBundle.load(::res, "stack_tower.recursion_fact4"))
    private val success = GenerationResult.Success(
        SceneEnvelope(loaded.scene, emptyMap(), "generated", "t"),
        loaded.manifest,
    )

    @Test fun pickerComesBeforeTheTourAndCanBeReturnedTo() {
        val picker = AppFlow().openPicker()
        assertIs<Screen.Picker>(picker.screen)
        val tour = picker.select(loaded)
        assertIs<Screen.Tour>(tour.screen)
        assertEquals(Screen.Picker(), tour.openPicker().screen)
        assertSame(tour, tour.select(loaded))
        assertEquals(Screen.Prompt, picker.showPrompt().screen)
    }

    @Test fun badSelectionKeepsThePickerWithAnError() {
        val flow = AppFlow().openPicker().select(SceneBundle.Result.Failed("broken"))
        assertEquals(Screen.Picker("broken"), flow.screen)
        assertIs<Screen.Tour>(flow.select(loaded).screen)
    }

    @Test fun successfulGenerationStillOpensTheTour() {
        val waiting = AppFlow().startGeneration("  recursion ")
        assertEquals(Screen.Generating("recursion", 1), waiting.screen)
        assertSame(waiting, waiting.startGeneration("again"))
        assertIs<Screen.Tour>(waiting.finishGeneration(1, success).screen)
        val failed = waiting.finishGeneration(1, GenerationResult.Failure("down"))
        assertEquals(Screen.Failed("recursion", "down"), failed.screen)
        assertEquals(Screen.Generating("recursion", 2), failed.startGeneration("recursion").screen)
    }

    @Test fun cancelledAndStaleResultsAreIgnored() {
        val cancelled = AppFlow().startGeneration("a").cancelGeneration()
        assertEquals(Screen.Prompt, cancelled.screen)
        assertSame(cancelled, cancelled.finishGeneration(1, success))
        val newer = cancelled.startGeneration("b")
        assertSame(newer, newer.finishGeneration(1, success))
        val picker = cancelled.openPicker()
        assertSame(picker, picker.finishGeneration(1, success))
        assertSame(picker, picker.cancelGeneration())
    }

    @Test fun cancellationRunsItsActionOnceEvenIfRegisteredLate() {
        val runs = AtomicInteger()
        val early = Cancellation().apply { onCancel { runs.incrementAndGet() } }
        early.cancel(); early.cancel()
        assertEquals(1, runs.get())
        Cancellation().apply { cancel() }.onCancel { runs.incrementAndGet() }
        assertEquals(2, runs.get())
    }

    @Test fun cancellingAbortsARequestThatIsWaitingForTheService() {
        val received = CountDownLatch(1)
        val release = CountDownLatch(1)
        val requests = AtomicInteger()
        val server = HttpServer.create(InetSocketAddress("127.0.0.1", 0), 0)
        server.createContext("/scenes") { exchange ->
            requests.incrementAndGet()
            exchange.requestBody.readBytes()
            received.countDown()
            release.await(30, TimeUnit.SECONDS) // never answers while the client is waiting
            exchange.close()
        }
        server.start()
        try {
            val client = HttpGenerationClient("http://127.0.0.1:${server.address.port}", { loaded.manifest })
            val cancellation = Cancellation()
            var result: GenerationResult? = null
            val worker = thread { result = client.generate("x", cancellation) }
            assertTrue(received.await(5, TimeUnit.SECONDS))
            Thread.sleep(200)
            cancellation.cancel()
            worker.join(5_000)
            assertTrue(!worker.isAlive, "request was not aborted")
            assertIs<GenerationResult.Failure>(result)
            assertEquals(1, requests.get())
        } finally {
            release.countDown()
            server.stop(0)
        }
    }
}
